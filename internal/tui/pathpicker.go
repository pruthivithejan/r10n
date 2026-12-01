package tui

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"

	"github.com/charmbracelet/bubbles/key"
	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/huh"
	"github.com/charmbracelet/x/ansi"
	"github.com/pruthivithejan/r10n/internal/backend"
)

type pathChoice struct {
	label  string
	path   string
	browse bool
}

var errPreviousStep = errors.New("previous form step")

// pathPicker uses the same directory choices in the full-screen and linear forms.
type pathPicker struct {
	field                    backend.Field
	name, title, description string
	directory, defaultPath   string
	value                    *string
	optional                 bool
	hidden                   bool
	choices                  []pathChoice
	cursor, width, height    int
	issue                    string
	check                    func(string) error
	theme                    *huh.Theme
	first                    bool
}

func isExistingPath(widget backend.Widget) bool {
	return widget == backend.FileWidget || widget == backend.DirectoryWidget || widget == backend.PathWidget
}

func pathLabel(path string) string {
	return SafeText(strings.NewReplacer("\n", `\n`, "\r", `\r`, "\t", `\t`).Replace(path))
}

func (p *pathPicker) acceptsFile(path string) bool {
	return p.field.Widget != backend.DirectoryWidget &&
		slices.Contains(p.field.Extensions, strings.ToLower(filepath.Ext(path)))
}

func (p *pathPicker) formatHint() string {
	if len(p.field.Extensions) == 0 {
		return ""
	}
	return "Formats · " + SafeText(strings.Join(p.field.Extensions, ", "))
}

func (p *pathPicker) validate(path string) error {
	if path == "" && p.optional || path != "" && p.field.AllowMissingDefault && path == p.defaultPath {
		return nil
	}
	if path == "" {
		return errors.New("choose an existing path")
	}
	info, err := os.Stat(path)
	if err != nil {
		return errors.New("the selected path is unavailable")
	}
	if info.IsDir() && p.field.Widget != backend.FileWidget || info.Mode().IsRegular() && p.acceptsFile(path) {
		return nil
	}
	return errors.New("the selected path has the wrong type")
}

func (p *pathPicker) load() {
	p.issue = ""
	p.choices = p.choices[:0]
	p.cursor = 0
	if p.optional {
		p.choices = append(p.choices, pathChoice{label: "Skip this input"})
	}
	if p.defaultPath != "" && p.validate(p.defaultPath) == nil {
		p.choices = append(p.choices, pathChoice{label: "Use default · " + pathLabel(p.defaultPath), path: p.defaultPath})
	}
	if p.field.Widget != backend.FileWidget {
		p.choices = append(p.choices, pathChoice{label: "Use this folder", path: p.directory})
	}
	entries, err := os.ReadDir(p.directory)
	var folders, files []pathChoice
	if parent := filepath.Dir(p.directory); parent != p.directory {
		folders = append(folders, pathChoice{label: "../  Parent folder", path: parent, browse: true})
	}
	if err != nil {
		p.choices = append(p.choices, folders...)
		p.issue = "Cannot read this folder. Choose its parent to keep browsing."
		return
	}
	for _, entry := range entries {
		name := entry.Name()
		if !p.hidden && strings.HasPrefix(name, ".") {
			continue
		}
		path := filepath.Join(p.directory, name)
		dir, regular := entry.IsDir(), entry.Type().IsRegular()
		if entry.Type()&os.ModeSymlink != 0 {
			info, err := os.Stat(path)
			if err != nil {
				continue
			}
			dir, regular = info.IsDir(), info.Mode().IsRegular()
		}
		switch {
		case dir:
			folders = append(folders, pathChoice{label: pathLabel(name) + "/", path: path, browse: true})
		case regular && p.acceptsFile(path):
			files = append(files, pathChoice{label: pathLabel(name), path: path})
		}
	}
	p.choices = append(p.choices, files...)
	p.choices = append(p.choices, folders...)
	if !p.optional && p.field.Widget == backend.FileWidget && p.defaultPath == "" && len(files) == 0 {
		p.issue = "No matching files here. Browse another folder."
	}
}

func (p *pathPicker) choose(choice pathChoice) (done bool) {
	if choice.browse {
		p.directory = choice.path
		p.load()
		return false
	}
	if err := p.validate(choice.path); err != nil {
		p.issue = err.Error()
		return false
	}
	if p.check != nil {
		if err := p.check(choice.path); err != nil {
			p.issue = err.Error()
			return false
		}
	}
	*p.value = choice.path
	return true
}

func (p *pathPicker) Init() tea.Cmd { return nil }
func (p *pathPicker) Focus() tea.Cmd {
	p.load()
	for i, choice := range p.choices {
		if !choice.browse && *p.value != "" && choice.path == *p.value {
			p.cursor = i
			break
		}
	}
	return nil
}
func (p *pathPicker) Blur() tea.Cmd                        { return nil }
func (p *pathPicker) Error() error                         { return nil }
func (p *pathPicker) Skip() bool                           { return false }
func (p *pathPicker) Zoom() bool                           { return false }
func (p *pathPicker) GetKey() string                       { return p.name }
func (p *pathPicker) GetValue() any                        { return *p.value }
func (p *pathPicker) Run() error                           { return huh.Run(p) }
func (p *pathPicker) WithAccessible(bool) huh.Field        { return p }
func (p *pathPicker) WithKeyMap(*huh.KeyMap) huh.Field     { return p }
func (p *pathPicker) WithTheme(theme *huh.Theme) huh.Field { p.theme = theme; return p }
func (p *pathPicker) WithWidth(width int) huh.Field        { p.width = width; return p }
func (p *pathPicker) WithHeight(height int) huh.Field      { p.height = height; return p }
func (p *pathPicker) WithPosition(position huh.FieldPosition) huh.Field {
	p.first = position.IsFirst()
	return p
}

func (p *pathPicker) KeyBinds() []key.Binding { return nil }

func (p *pathPicker) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	press, ok := msg.(tea.KeyMsg)
	if !ok {
		return p, nil
	}
	last := max(0, len(p.choices)-1)
	switch press.String() {
	case "up", "k":
		p.cursor = max(0, p.cursor-1)
	case "down", "j":
		p.cursor = min(last, p.cursor+1)
	case "pgup":
		p.cursor = max(0, p.cursor-p.visibleRows())
	case "pgdown":
		p.cursor = min(last, p.cursor+p.visibleRows())
	case "home":
		p.cursor = 0
	case "end":
		p.cursor = last
	case "left", "h":
		p.choose(pathChoice{browse: true, path: filepath.Dir(p.directory)})
	case ".":
		p.hidden = !p.hidden
		p.load()
	case "shift+tab":
		if !p.first {
			return p, huh.PrevField
		}
	case "enter", "right", "l":
		if len(p.choices) > 0 {
			choice := p.choices[p.cursor]
			if (press.String() == "enter" || choice.browse) && p.choose(choice) {
				return p, huh.NextField
			}
		}
	}
	return p, nil
}

func (p *pathPicker) visibleRows() int {
	overhead := 6
	if len(p.field.Extensions) > 0 {
		overhead++
	}
	return min(12, max(1, p.height-overhead))
}

func (p *pathPicker) View() string {
	width := p.width
	if width <= 0 {
		width = 70
	}
	theme := p.theme
	if theme == nil {
		theme = huh.ThemeBase()
	}
	styles := theme.Focused
	width = max(1, width-styles.Base.GetHorizontalFrameSize())
	line := func(text string) string { return ansi.Truncate(text, width, "…") }
	location := p.directory
	if location == "" {
		location = "."
	}
	rows := []string{
		styles.Title.Render(line(p.title)),
		styles.Description.Render(line(p.description)),
	}
	if formats := p.formatHint(); formats != "" {
		rows = append(rows, styles.Description.Render(line(formats)))
	}
	rows = append(rows, styles.Description.Render(ansi.TruncateLeft(pathLabel(location), width, "…")))
	start := max(0, p.cursor-p.visibleRows()+1)
	for i := start; i < min(len(p.choices), start+p.visibleRows()); i++ {
		label := p.choices[i].label
		if i == p.cursor {
			rows = append(rows, styles.SelectSelector.UnsetString().Render(line("❯ "+label)))
		} else {
			rows = append(rows, styles.Option.Render(line("  "+label)))
		}
	}
	if p.issue != "" {
		rows = append(rows, styles.Description.Render(line(p.issue)))
	}
	rows = append(rows, styles.Description.Render(line("↑/↓ move · Enter choose · ← parent · . hidden")))
	help := "Esc cancel"
	if !p.first {
		help = "Shift+Tab previous step · " + help
	}
	rows = append(rows, styles.Description.Render(line(help)))
	return styles.Base.Render(strings.Join(rows, "\n"))
}

func (p *pathPicker) RunAccessible(w io.Writer, r io.Reader) error {
	p.load()
	reader := bufio.NewReader(r)
	fmt.Fprintln(w, p.title)
	fmt.Fprintln(w, p.description)
	if formats := p.formatHint(); formats != "" {
		fmt.Fprintln(w, formats)
	}
	for {
		fmt.Fprintln(w, pathLabel(p.directory))
		if p.issue != "" {
			fmt.Fprintln(w, p.issue)
		}
		for i, choice := range p.choices {
			fmt.Fprintf(w, "%d. %s\n", i+1, choice.label)
		}
		fmt.Fprint(w, "Choose a number, . for hidden files, b for previous step, or q to cancel: ")
		line, err := reader.ReadString('\n')
		if err != nil {
			return err
		}
		switch input := strings.TrimSpace(line); input {
		case "q":
			return huh.ErrUserAborted
		case "b":
			return errPreviousStep
		case ".":
			p.hidden = !p.hidden
			p.load()
		default:
			i, err := strconv.Atoi(input)
			if err != nil || i < 1 || i > len(p.choices) {
				fmt.Fprintln(w, "Choose a number from the list.")
			} else if p.choose(p.choices[i-1]) {
				return nil
			}
		}
	}
}
