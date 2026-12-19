// Package tui implements the native Charm interface over the Python contract.
package tui

import (
	"context"
	"fmt"
	"math"
	"os"
	"slices"
	"strconv"
	"strings"
	"unicode/utf8"

	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/huh"
	"github.com/charmbracelet/lipgloss"
	"github.com/pruthivithejan/r10n/internal/backend"
	"github.com/pruthivithejan/r10n/internal/brand"
)

type fieldValue struct {
	text string
	flag bool
}

// ParseField shares schema-driven scalar validation between forms and flags.
// Python remains the final validation authority for model-level constraints.
func ParseField(field backend.Field, text string, required bool) (any, error) {
	field, nullable := field.Scalar()
	if text == "" && nullable {
		return nil, nil
	}
	if text == "" && (required || field.Type != "string") {
		return nil, fmt.Errorf("a value is required")
	}
	if len(field.Enum) > 0 {
		for _, option := range field.Enum {
			if option == text {
				return text, nil
			}
		}
		return nil, fmt.Errorf("choose one of %s", strings.Join(field.Enum, ", "))
	}
	if field.Type == "string" {
		if utf8.RuneCountInString(text) < field.MinLength {
			return nil, fmt.Errorf("use at least %d characters", field.MinLength)
		}
		return text, nil
	}
	var number float64
	var value any
	switch field.Type {
	case "integer":
		integer, err := strconv.ParseInt(text, 10, 64)
		if err != nil {
			return nil, fmt.Errorf("enter a whole number")
		}
		number, value = float64(integer), integer
	case "number":
		decimal, err := strconv.ParseFloat(text, 64)
		if err != nil || math.IsNaN(decimal) || math.IsInf(decimal, 0) {
			return nil, fmt.Errorf("enter a finite number")
		}
		number, value = decimal, decimal
	default:
		return nil, fmt.Errorf("unsupported input type %q; use r10n run --input-json", field.Type)
	}
	if field.Minimum != nil && number < *field.Minimum {
		return nil, fmt.Errorf("must be at least %g", *field.Minimum)
	}
	if field.Maximum != nil && number > *field.Maximum {
		return nil, fmt.Errorf("must be at most %g", *field.Maximum)
	}
	if field.ExclusiveMinimum != nil && number <= *field.ExclusiveMinimum {
		return nil, fmt.Errorf("must be greater than %g", *field.ExclusiveMinimum)
	}
	return value, nil
}

type formInputs struct {
	task     backend.Automation
	required map[string]bool
	values   map[string]*fieldValue
	pickers  map[string]*pathPicker
}

func fieldTitle(name string, schema backend.Field) string {
	if schema.Title == "" {
		return SafeText(strings.ReplaceAll(name, "_", " "))
	}
	return SafeText(schema.Title)
}

func inputForm(task backend.Automation) (*huh.Form, *formInputs, error) {
	required := map[string]bool{}
	for _, name := range task.InputSchema.Required {
		required[name] = true
	}
	inputs := &formInputs{task: task, required: required, values: map[string]*fieldValue{}, pickers: map[string]*pathPicker{}}
	var directory string
	fields := make([]huh.Field, 0, len(task.FieldOrder))
	for index, name := range task.FieldOrder {
		schema := task.InputSchema.Properties[name]
		scalar, nullable := schema.Scalar()
		value := &fieldValue{}
		inputs.values[name] = value
		title := fieldTitle(name, schema)
		description := SafeText(schema.Description)
		if schema.Default != nil && scalar.Type != "boolean" {
			value.text = fmt.Sprint(schema.Default)
		}
		if isExistingPath(schema.Widget) {
			if directory == "" {
				var err error
				directory, err = os.Getwd()
				if err != nil {
					return nil, nil, fmt.Errorf("open working directory: %w", err)
				}
			}
			picker := &pathPicker{
				field: schema, name: name, title: title, description: description,
				directory: directory, value: &value.text, defaultPath: value.text, optional: nullable,
			}
			if slices.Contains(task.FieldOrder[:index], schema.PairedWith) {
				picker.check = func(path string) error { return inputs.checkPair(name, path) }
			}
			inputs.pickers[name] = picker
			fields = append(fields, picker)
			continue
		}
		if nullable {
			description += " (optional, leave blank to omit)"
		}
		if scalar.Type == "boolean" {
			value.flag, _ = schema.Default.(bool)
			fields = append(fields, huh.NewConfirm().Key(name).Title(title).
				Description(description).Value(&value.flag).Affirmative("Yes").Negative("No"))
			continue
		}
		if len(scalar.Enum) > 0 {
			options := make([]huh.Option[string], 0, len(scalar.Enum))
			for _, option := range scalar.Enum {
				options = append(options, huh.NewOption(pathLabel(option), option))
			}
			fields = append(fields, huh.NewSelect[string]().Key(name).Title(title).
				Description(description).Options(options...).Value(&value.text))
			continue
		}
		if scalar.Type != "string" && scalar.Type != "integer" && scalar.Type != "number" {
			return nil, nil, fmt.Errorf("%s: unsupported form input %s; use r10n run --input-json", name, scalar.Type)
		}
		fields = append(fields, huh.NewInput().Key(name).Title(title).
			Description(description).Value(&value.text).Validate(func(text string) error {
			_, err := ParseField(schema, text, required[name])
			return err
		}))
	}
	// One input per step keeps long descriptions usable in small terminals.
	groups := make([]*huh.Group, 0, len(fields))
	for index, field := range fields {
		groups = append(groups, huh.NewGroup(field).
			Title(fmt.Sprintf("Step %d/%d", index+1, len(fields))))
	}
	return huh.NewForm(groups...), inputs, nil
}

func (f *formInputs) checkPair(name, text string) error {
	other := f.task.InputSchema.Properties[name].PairedWith
	if paired, ok := f.values[other]; ok && (text == "") != (paired.text == "") {
		title := fieldTitle(other, f.task.InputSchema.Properties[other])
		if text == "" {
			return fmt.Errorf("choose this file or go back and skip %s", title)
		}
		return fmt.Errorf("go back and choose %s, or skip both files", title)
	}
	return nil
}

func (f *formInputs) profileName() string {
	for _, name := range f.task.FieldOrder {
		if f.task.InputSchema.Properties[name].Widget == backend.ProfileWidget {
			return f.values[name].text
		}
	}
	return ""
}

func (f *formInputs) value(name string) (any, error) {
	schema := f.task.InputSchema.Properties[name]
	scalar, _ := schema.Scalar()
	value := f.values[name]
	if scalar.Type == "boolean" {
		return value.flag, nil
	}
	if picker := f.pickers[name]; picker != nil {
		if err := picker.validate(value.text); err != nil {
			return nil, err
		}
	}
	return ParseField(schema, value.text, f.required[name])
}

func (f *formInputs) collect() (map[string]any, error) {
	payload := make(map[string]any, len(f.values))
	for _, name := range f.task.FieldOrder {
		if err := f.checkPair(name, f.values[name].text); err != nil {
			return nil, fmt.Errorf("%s: %w", name, err)
		}
		value, err := f.value(name)
		if err != nil {
			return nil, fmt.Errorf("%s: %w", name, err)
		}
		payload[name] = value
	}
	return payload, nil
}

// RunForm runs a reusable Huh form with r10n's keyboard, accessibility and brand settings.
func RunForm(ctx context.Context, form *huh.Form) error {
	if !Interactive() {
		return fmt.Errorf("this action requires an interactive terminal")
	}
	var err error
	if ctx, err = ResolveSettings(ctx); err != nil {
		return err
	}
	return runForm(ctx, form)
}

func runForm(ctx context.Context, form *huh.Form) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	prefs := DisplayPreferences(ctx)
	form.WithTheme(theme(prefs.Palette)).WithOutput(stderr).WithInput(stdin).WithAccessible(prefs.Accessible)
	if !prefs.Accessible {
		form.WithProgramOptions(tea.WithAltScreen())
	}
	var err error
	if prefs.Accessible {
		// huh's plain-prompt runner does not observe context cancellation.
		// Allow the CLI to exit on a signal even while a prompt waits for input.
		finished := make(chan error, 1)
		go func() { finished <- form.RunWithContext(ctx) }()
		select {
		case <-ctx.Done():
			return ctx.Err()
		case err = <-finished:
		}
	} else {
		err = form.RunWithContext(ctx)
	}
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if err == huh.ErrUserAborted {
		return context.Canceled
	}
	return err
}

func theme(palettes ...brand.Palette) *huh.Theme {
	palette := resolvedPalette(palettes)
	colors := palette.Accent()
	focus := brand.FocusAccent()
	onAccent := palette.OnAccent()
	text, chrome := palette.Foreground(), palette.Chrome()
	// Start from the uncolored layout, not Charm's pink/purple theme. Field
	// text stays white/gray; the palette is reserved for chrome and decoration.
	t := huh.ThemeBase()
	t.Focused.Base = t.Focused.Base.BorderForeground(focus)
	t.Focused.Card = t.Focused.Base
	t.Focused.Title = t.Focused.Title.Foreground(text).Bold(true)
	t.Focused.NoteTitle = t.Focused.Title.MarginBottom(1)
	t.Focused.Description = t.Focused.Description.Foreground(chrome)
	t.Focused.ErrorIndicator = t.Focused.ErrorIndicator.Foreground(lipgloss.Color("1"))
	t.Focused.ErrorMessage = t.Focused.ErrorMessage.Foreground(lipgloss.Color("1"))
	t.Focused.Directory = t.Focused.Directory.Foreground(chrome)
	t.Focused.File = t.Focused.File.Foreground(text)
	t.Focused.SelectSelector = t.Focused.SelectSelector.Foreground(focus)
	t.Focused.NextIndicator = t.Focused.NextIndicator.Foreground(focus)
	t.Focused.PrevIndicator = t.Focused.PrevIndicator.Foreground(focus)
	t.Focused.Option = t.Focused.Option.Foreground(text)
	t.Focused.MultiSelectSelector = t.Focused.MultiSelectSelector.Foreground(focus)
	t.Focused.SelectedOption = t.Focused.SelectedOption.Foreground(text)
	t.Focused.SelectedPrefix = t.Focused.SelectedPrefix.Foreground(focus)
	t.Focused.UnselectedOption = t.Focused.UnselectedOption.Foreground(text)
	t.Focused.UnselectedPrefix = t.Focused.UnselectedPrefix.Foreground(chrome)
	t.Focused.TextInput.Cursor = t.Focused.TextInput.Cursor.Foreground(focus)
	t.Focused.TextInput.Prompt = t.Focused.TextInput.Prompt.Foreground(chrome)
	t.Focused.TextInput.Text = t.Focused.TextInput.Text.Foreground(text)
	t.Focused.TextInput.Placeholder = t.Focused.TextInput.Placeholder.Foreground(chrome)
	t.Focused.FocusedButton = t.Focused.FocusedButton.Foreground(onAccent).Background(colors)
	t.Focused.BlurredButton = t.Focused.BlurredButton.Foreground(text).Background(palette.Surface())
	t.Focused.Next = t.Focused.FocusedButton
	t.Blurred = t.Focused
	t.Blurred.Base = t.Focused.Base.BorderStyle(lipgloss.HiddenBorder())
	t.Blurred.Card = t.Blurred.Base
	t.Blurred.FocusedButton = t.Focused.BlurredButton
	t.Blurred.Next = t.Focused.BlurredButton
	t.Blurred.NextIndicator = lipgloss.NewStyle()
	t.Blurred.PrevIndicator = lipgloss.NewStyle()
	t.Group.Title = t.Focused.Title
	t.Group.Description = t.Focused.Description
	t.Help.ShortKey = t.Help.ShortKey.Foreground(chrome)
	t.Help.FullKey = t.Help.FullKey.Foreground(chrome)
	t.Help.ShortDesc = t.Help.ShortDesc.Foreground(chrome)
	t.Help.FullDesc = t.Help.FullDesc.Foreground(chrome)
	t.Help.ShortSeparator = t.Help.ShortSeparator.Foreground(chrome)
	t.Help.FullSeparator = t.Help.FullSeparator.Foreground(chrome)
	return t
}
