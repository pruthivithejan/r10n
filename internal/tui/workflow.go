package tui

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"strconv"
	"strings"

	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/huh"
	"github.com/pruthivithejan/r10n/internal/backend"
	"github.com/pruthivithejan/r10n/internal/brand"
	"github.com/pruthivithejan/r10n/internal/settings"
	"golang.org/x/term"
)

var stdin = os.Stdin
var stdout io.Writer = os.Stdout
var stderr io.Writer = os.Stderr

// SetIO connects the terminal UI to the command's streams.
func SetIO(in *os.File, out, diagnostics io.Writer) { stdin, stdout, stderr = in, out, diagnostics }

// Preferences hold display choices for one command invocation.
type Preferences struct {
	Accessible    bool
	ReducedMotion bool
	Palette       brand.Palette
}

type preferenceKey struct{}
type overrideKey struct{}

// WithOverrides applies command-line flags to this invocation only.
func WithOverrides(ctx context.Context, accessible, reducedMotion bool) context.Context {
	return context.WithValue(ctx, overrideKey{}, Preferences{Accessible: accessible, ReducedMotion: reducedMotion})
}

// ResolveSettings loads persisted preferences and applies environment and CLI overrides.
func ResolveSettings(ctx context.Context) (context.Context, error) {
	if _, ok := ctx.Value(preferenceKey{}).(Preferences); ok {
		return ctx, nil
	}
	document, err := settings.Load()
	if err != nil {
		return ctx, fmt.Errorf("load r10n settings: %w", err)
	}
	prefs := Preferences{Accessible: document.Accessible, ReducedMotion: document.ReducedMotion, Palette: brand.Palette(document.Theme)}
	if value := os.Getenv("R10N_ACCESSIBLE"); value != "" {
		prefs.Accessible = value == "1"
	}
	if value := os.Getenv("R10N_NO_MOTION"); value != "" {
		prefs.ReducedMotion = value == "1"
	}
	if value := os.Getenv("R10N_THEME"); value != "" {
		prefs.Palette = brand.Palette(value)
	}
	if flags, ok := ctx.Value(overrideKey{}).(Preferences); ok {
		prefs.Accessible = prefs.Accessible || flags.Accessible
		prefs.ReducedMotion = prefs.ReducedMotion || flags.ReducedMotion
	}
	return context.WithValue(ctx, preferenceKey{}, prefs), nil
}

// DisplayPreferences returns the preferences resolved for this invocation.
func DisplayPreferences(ctx context.Context) Preferences {
	if prefs, ok := ctx.Value(preferenceKey{}).(Preferences); ok {
		return prefs
	}
	flags, _ := ctx.Value(overrideKey{}).(Preferences)
	return Preferences{Accessible: flags.Accessible || os.Getenv("R10N_ACCESSIBLE") == "1", ReducedMotion: flags.ReducedMotion || os.Getenv("R10N_NO_MOTION") == "1", Palette: brand.Palette(os.Getenv("R10N_THEME"))}
}
func Interactive() bool {
	return term.IsTerminal(int(stdin.Fd())) && term.IsTerminal(int(os.Stderr.Fd()))
}
func formatValue(value any) string {
	if value == nil {
		return "(none)"
	}
	switch value.(type) {
	case map[string]any, []any:
		raw, _ := json.Marshal(value)
		return string(raw)
	default:
		return fmt.Sprint(value)
	}
}

func PrintEvent(out io.Writer, event backend.Event, jsonOutput bool) error {
	return printEvent(out, event, jsonOutput)
}

func confirm(ctx context.Context, task backend.Automation, payload map[string]any, yes bool) error {
	if yes {
		return nil
	}
	if !Interactive() {
		return &backend.RunError{Code: 2, Message: "confirmation requires a terminal; review inputs and add --yes"}
	}
	resolved := map[string]any{}
	for name, field := range task.InputSchema.Properties {
		resolved[name] = field.Default
	}
	for name, value := range payload {
		resolved[name] = value
	}
	if err := writeTable(stderr, "Review "+task.Title, resolved, DisplayPreferences(ctx).Palette); err != nil {
		return err
	}
	if task.Confirmation != "" {
		fmt.Fprintln(stderr, SafeText(task.Confirmation))
	}
	var approved bool
	if err := runForm(ctx, huh.NewForm(huh.NewGroup(huh.NewConfirm().Title("Run this automation?").
		Description("Outputs may be overwritten. Review paths and options.").Affirmative("Run").Negative("Cancel").Value(&approved)))); err != nil {
		return err
	}
	if !approved {
		return context.Canceled
	}
	return nil
}

func Execute(ctx context.Context, engine backend.Backend, task backend.Automation, payload map[string]any, yes, jsonOutput bool) error {
	if Interactive() {
		var err error
		if ctx, err = ResolveSettings(ctx); err != nil {
			return err
		}
	}
	if err := confirm(ctx, task, payload, yes); err != nil {
		return err
	}
	if Interactive() && !jsonOutput {
		return executeInteractive(ctx, engine, task, payload)
	}
	return engine.Stream(ctx, task.ID, payload, func(e backend.Event) error { return printEvent(stdout, e, jsonOutput, DisplayPreferences(ctx).Palette) })
}

func RunTask(ctx context.Context, engine backend.Backend, task backend.Automation) error {
	if !Interactive() {
		return &backend.RunError{Code: 2, Message: "native forms require a terminal; supply command flags and --yes or use run --input-json"}
	}
	var err error
	if ctx, err = ResolveSettings(ctx); err != nil {
		return err
	}
	prefs := DisplayPreferences(ctx)
	var inputs *formInputs
	var profile profileStatus
	if prefs.Accessible {
		fmt.Fprintln(stderr, prefs.Palette.Banner(true))
		fmt.Fprintln(stderr, heading(prefs.Palette).Render(SafeText(task.Title)), SafeText(task.Description))
		if task.SetupHint == "" {
			_, inputs, err = inputForm(task)
			if err != nil {
				return err
			}
			if err = runAccessibleInputs(ctx, engine, inputs); err != nil {
				return err
			}
			profile.name = inputs.profileName()
		}
	} else {
		page, err := newTaskPage(task, prefs)
		if err != nil {
			return err
		}
		inputs = page.inputs
		checkCtx, cancelChecks := context.WithCancel(ctx)
		page.checkProfile = func(name string) tea.Cmd {
			return func() tea.Msg {
				issue, err := engine.ProfileIssue(checkCtx, task.ID, name)
				if err != nil {
					issue = "Cannot check the selected profile. Review your system settings."
				}
				return profileStatus{name: name, issue: issue}
			}
		}
		final, err := tea.NewProgram(
			page,
			tea.WithAltScreen(),
			tea.WithContext(ctx),
			tea.WithInput(stdin),
			tea.WithOutput(stderr),
		).Run()
		cancelChecks()
		if err != nil {
			if ctx.Err() != nil {
				return context.Canceled
			}
			return err
		}
		if final.(*taskPage).form.State == huh.StateAborted {
			return context.Canceled
		}
		profile = final.(*taskPage).profile
	}
	if task.SetupHint != "" {
		return &backend.RunError{Code: 2, Message: task.SetupHint}
	}
	payload, err := inputs.collect()
	if err != nil {
		return err
	}
	if name := inputs.profileName(); name != "" {
		if name != profile.name || profile.pending {
			profile.issue, err = engine.ProfileIssue(ctx, task.ID, name)
			if err != nil {
				return err
			}
		}
		if profile.issue != "" {
			return &backend.RunError{Code: 2, Message: profile.issue}
		}
	}
	return Execute(ctx, engine, task, payload, false, false)
}

func runAccessibleInputs(ctx context.Context, engine backend.Backend, inputs *formInputs) error {
	finished := make(chan error, 1)
	go func() {
		reader := bufio.NewReader(stdin)
		for index := 0; index < len(inputs.task.FieldOrder); {
			if err := ctx.Err(); err != nil {
				finished <- err
				return
			}
			name := inputs.task.FieldOrder[index]
			schema := inputs.task.InputSchema.Properties[name]
			fmt.Fprintf(stderr, "\nStep %d/%d\n", index+1, len(inputs.task.FieldOrder))
			if schema.Setup != "" {
				fmt.Fprintln(stderr, SafeText(schema.Setup))
			}
			err := inputs.promptAccessibleInput(stderr, reader, name)
			switch {
			case errors.Is(err, errPreviousStep):
				index = max(0, index-1)
				continue
			case errors.Is(err, huh.ErrUserAborted), errors.Is(err, io.EOF):
				finished <- context.Canceled
				return
			case err != nil:
				finished <- err
				return
			}
			if schema.Widget == backend.ProfileWidget {
				issue, err := engine.ProfileIssue(ctx, inputs.task.ID, inputs.profileName())
				if err == nil && issue != "" {
					err = &backend.RunError{Code: 2, Message: issue}
				}
				if err != nil {
					finished <- err
					return
				}
			}
			index++
		}
		finished <- nil
	}()
	select {
	case <-ctx.Done():
		return ctx.Err()
	case err := <-finished:
		return err
	}
}

func (f *formInputs) promptAccessibleInput(w io.Writer, r *bufio.Reader, name string) error {
	if picker := f.pickers[name]; picker != nil {
		return picker.RunAccessible(w, r)
	}
	schema := f.task.InputSchema.Properties[name]
	field, _ := schema.Scalar()
	value := f.values[name]
	fmt.Fprintln(w, fieldTitle(name, schema))
	if schema.Description != "" {
		fmt.Fprintln(w, SafeText(schema.Description))
	}
	prompt := "> "
	switch {
	case field.Type == "boolean":
		prompt = fmt.Sprintf("Yes or no [%s]: ", map[bool]string{true: "yes", false: "no"}[value.flag])
	case len(field.Enum) > 0:
		for i, option := range field.Enum {
			fmt.Fprintf(w, "%d. %s\n", i+1, pathLabel(option))
		}
		prompt = "Choose a number: "
	}
	if value.text != "" {
		fmt.Fprintln(w, "Press Enter to keep "+pathLabel(value.text)+".")
	}
	for {
		fmt.Fprint(w, prompt)
		line, err := r.ReadString('\n')
		if err != nil {
			return err
		}
		text := strings.TrimSpace(line)
		if field.Type == "boolean" {
			switch strings.ToLower(text) {
			case "":
				return nil
			case "y", "yes", "n", "no":
				value.flag = strings.HasPrefix(strings.ToLower(text), "y")
				return nil
			default:
				fmt.Fprintln(w, "Enter yes or no.")
				continue
			}
		}
		if text == "" {
			text = value.text
		} else if len(field.Enum) > 0 {
			index, err := strconv.Atoi(text)
			if err != nil || index < 1 || index > len(field.Enum) {
				fmt.Fprintln(w, "Choose a number from the list.")
				continue
			}
			text = field.Enum[index-1]
		}
		if _, err := ParseField(schema, text, f.required[name]); err != nil {
			fmt.Fprintln(w, err)
			continue
		}
		value.text = text
		return nil
	}
}

func pickAccessibleEntry(ctx context.Context, entries []launcherEntry) (string, error) {
	groups := groupEntries(entries)
	for {
		var chosenGroup string
		groupOptions := make([]huh.Option[string], 0, len(groups))
		for _, group := range groups {
			label := fmt.Sprintf("%s (%d)", group.name, len(group.entries))
			if group.description != "" {
				label += " — " + group.description
			}
			groupOptions = append(groupOptions, huh.NewOption(SafeText(label), group.name))
		}
		if err := runForm(ctx, huh.NewForm(huh.NewGroup(huh.NewSelect[string]().Title("r10n · Routine automation").
			Description("Choose a role.").Options(groupOptions...).Value(&chosenGroup)))); err != nil {
			return "", err
		}
		var groupEntries []launcherEntry
		for _, group := range groups {
			if group.name == chosenGroup {
				groupEntries = group.entries
				break
			}
		}
		options := make([]huh.Option[string], 0, len(groupEntries)+1)
		for _, entry := range groupEntries {
			options = append(options, huh.NewOption(SafeText(entry.id+" · "+entry.title+" — "+entry.description), entry.id))
		}
		options = append(options, huh.NewOption("Back to roles", "__back__"))
		var selected string
		if err := runForm(ctx, huh.NewForm(huh.NewGroup(huh.NewSelect[string]().Title(SafeText(chosenGroup)).
			Description("Choose an automation.").Options(options...).Value(&selected)))); err != nil {
			return "", err
		}
		if selected != "__back__" {
			return selected, nil
		}
	}
}

func Picker(ctx context.Context, engine backend.Backend, catalog backend.Catalog, commands ...LauncherCommand) error {
	if !Interactive() {
		return &backend.RunError{Code: 2, Message: "native forms require a terminal"}
	}
	var err error
	if ctx, err = ResolveSettings(ctx); err != nil {
		return err
	}
	entries := make([]launcherEntry, 0, len(catalog.Automations)+len(commands))
	for _, task := range catalog.Automations {
		entries = append(entries, launcherEntry{
			id:          task.ID,
			title:       task.Title,
			description: task.Description,
			category:    task.Category,
			roles:       task.Roles,
		})
	}
	for _, command := range commands {
		entries = append(entries, launcherEntry{
			id:          command.ID,
			title:       command.Title,
			description: command.Description,
			category:    command.Category,
			roles:       command.Roles,
		})
	}
	for {
		prefs := DisplayPreferences(ctx)
		var selected string
		if prefs.Accessible {
			selected, err = pickAccessibleEntry(ctx, entries)
			if err != nil {
				return err
			}
		} else {
			recent := []string{}
			if document, err := settings.Load(); err == nil {
				recent = document.RecentAutomations
			}
			model := newLauncher(entries, prefs, recent...)
			final, err := tea.NewProgram(model, tea.WithAltScreen(), tea.WithContext(ctx), tea.WithInput(stdin), tea.WithOutput(stderr)).Run()
			if err != nil {
				return err
			}
			selected = final.(launcherModel).selected
			if selected == "" {
				fmt.Fprintln(stderr, exitBanner(prefs))
				return nil
			}
			_ = settings.RecordRecent(selected)
		}
		for _, command := range commands {
			if command.ID == selected && command.Run != nil {
				if err := command.Run(ctx); err != nil {
					return err
				}
				selected = ""
				break
			}
		}
		for _, task := range catalog.Automations {
			if task.ID == selected {
				if err := RunTask(ctx, engine, task); err != nil {
					if !prefs.Accessible && task.SetupHint != "" && backend.ExitCode(err) == 2 {
						break
					}
					return err
				}
			}
		}
		if prefs.Accessible {
			var again bool
			if err := runForm(ctx, huh.NewForm(huh.NewGroup(huh.NewConfirm().Title("Run another automation?").Value(&again)))); err != nil {
				return err
			}
			if !again {
				return nil
			}
		}
	}
}
