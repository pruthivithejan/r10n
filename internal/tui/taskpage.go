package tui

import (
	"fmt"
	"slices"
	"strings"

	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/huh"
	"github.com/charmbracelet/lipgloss"
	"github.com/charmbracelet/x/ansi"
	r10n "github.com/pruthivithejan/r10n"
	"github.com/pruthivithejan/r10n/internal/backend"
	"github.com/pruthivithejan/r10n/internal/brand"
)

// taskPage renders one automation form beside its steps and prerequisites.
type taskPage struct {
	task         backend.Automation
	form         *huh.Form
	inputs       *formInputs
	palette      brand.Palette
	width        int
	height       int
	checkProfile func(string) tea.Cmd
	profile      profileStatus
}

type profileStatus struct {
	name, issue string
	pending     bool
}

func newTaskPage(task backend.Automation, prefs Preferences) (*taskPage, error) {
	form, inputs, err := inputForm(task)
	if err != nil {
		return nil, err
	}
	form.WithTheme(theme(prefs.Palette)).
		WithOutput(stderr).
		WithInput(stdin).
		WithAccessible(false)
	form.SubmitCmd = tea.Quit
	form.CancelCmd = tea.Quit
	page := &taskPage{task: task, form: form, inputs: inputs, palette: prefs.Palette, width: 80, height: 24}
	page.resize(80, 24)
	return page, nil
}

func (m *taskPage) Init() tea.Cmd {
	if m.task.SetupHint != "" {
		return nil
	}
	return tea.Batch(m.form.Init(), m.updateProfile())
}

func (m *taskPage) updateProfile() tea.Cmd {
	if m.checkProfile == nil {
		return nil
	}
	name := m.inputs.profileName()
	if name == "" || name == m.profile.name {
		return nil
	}
	m.profile = profileStatus{name: name, pending: true}
	return m.checkProfile(name)
}

func (m *taskPage) railWidth() int {
	if m.width < 72 {
		return 0
	}
	return min(34, max(24, m.width/4))
}

func (m *taskPage) formWidth() int {
	if rail := m.railWidth(); rail > 0 {
		return max(1, m.width-rail-4)
	}
	return max(1, m.width-2)
}

func (m *taskPage) resize(width, height int) {
	m.width, m.height = width, height
	formHeight := max(1, height-lipgloss.Height(m.header())-3)
	m.form.WithWidth(m.formWidth()).WithHeight(formHeight)
	for _, field := range m.inputs.pickers {
		field.WithHeight(max(1, formHeight-1))
	}
}

func (m *taskPage) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	if status, ok := msg.(profileStatus); ok {
		if status.name == m.profile.name {
			m.profile = status
		}
		m.resize(m.width, m.height)
		return m, nil
	}
	if size, ok := msg.(tea.WindowSizeMsg); ok {
		m.resize(size.Width, size.Height)
	}
	if press, ok := msg.(tea.KeyMsg); ok && press.String() == "esc" {
		if m.task.SetupHint != "" {
			return m, tea.Quit
		}
		msg = tea.KeyMsg{Type: tea.KeyCtrlC}
	}
	if m.task.SetupHint != "" {
		if press, ok := msg.(tea.KeyMsg); ok && (press.String() == "enter" || press.String() == "ctrl+c") {
			return m, tea.Quit
		}
		return m, nil
	}
	model, cmd := m.form.Update(msg)
	if form, ok := model.(*huh.Form); ok {
		m.form = form
	}
	if m.form.State == huh.StateCompleted || m.form.State == huh.StateAborted {
		return m, tea.Quit
	}
	if m.task.InputSchema.Properties[m.activeField()].Widget != backend.ProfileWidget {
		return m, tea.Batch(cmd, m.updateProfile())
	}
	return m, cmd
}

func (m *taskPage) missing(name string) bool {
	f := m.inputs
	if f.task.InputSchema.Properties[name].Widget == backend.ProfileWidget {
		return m.task.SetupHint != "" || (m.profile.name == f.values[name].text && m.profile.issue != "")
	}
	_, err := f.value(name)
	if err != nil {
		return true
	}
	other := f.values[f.task.InputSchema.Properties[name].PairedWith]
	return other != nil && other.text != "" && f.values[name].text == ""
}

func (m *taskPage) activeField() string {
	if m.task.SetupHint != "" {
		return ""
	}
	return m.form.GetFocusedField().GetKey()
}

func (m *taskPage) missingCount() int {
	count := 0
	for _, name := range m.task.FieldOrder {
		if m.missing(name) {
			count++
		}
	}
	return count
}

func (m *taskPage) setupNotes() []string {
	if m.task.SetupHint != "" {
		return []string{SafeText(m.task.SetupHint)}
	}
	if m.profile.name != "" && m.profile.name == m.inputs.profileName() {
		switch {
		case m.profile.pending:
			return []string{"Checking the selected profile…"}
		case m.profile.issue != "":
			return []string{SafeText(m.profile.issue)}
		}
	}
	var notes []string
	for _, name := range m.task.FieldOrder {
		if note := m.task.InputSchema.Properties[name].Setup; note != "" {
			notes = append(notes, SafeText(note))
		}
	}
	return notes
}

func (m *taskPage) rail() string {
	strong := lipgloss.NewStyle().Foreground(m.palette.Foreground()).Bold(true)
	chrome := lipgloss.NewStyle().Foreground(m.palette.Chrome())
	width := m.railWidth() - 2
	lines := []string{
		hatch(m.palette, width, 0),
		strong.Render("r10n"),
		hatch(m.palette, width, 1),
		chrome.Render(ansi.Truncate("v"+r10n.Version+" · "+pathLabel(currentLocation()), width, "…")),
	}
	if notes := m.setupNotes(); len(notes) > 0 {
		lines = append(lines, "", strong.Render("Setup"))
		for _, note := range notes {
			lines = append(lines, strings.Split(chrome.Width(width).Render(note), "\n")...)
		}
	}
	count := m.missingCount()
	status := "Inputs ready"
	if count > 0 {
		status = fmt.Sprintf("%d needed · ! missing", count)
	}
	lines = append(lines, "", strong.Render("Steps"), chrome.Render(status))
	active := m.activeField()
	order := m.task.FieldOrder
	available := max(1, m.height-len(lines)-3)
	start := min(max(0, slices.Index(order, active)-available/2), max(0, len(order)-available))
	for i := start; i < min(len(order), start+available); i++ {
		name := order[i]
		prefix := "  "
		if name == active {
			prefix = "› "
		}
		symbol := "✓ "
		if m.missing(name) {
			symbol = "! "
		} else if _, nullable := m.task.InputSchema.Properties[name].Scalar(); nullable && m.inputs.values[name].text == "" {
			symbol = "· "
		}
		label := ansi.Truncate(fmt.Sprintf("%s%s%d. %s", prefix, symbol, i+1, fieldTitle(name, m.task.InputSchema.Properties[name])), width, "…")
		style := chrome
		if name == active {
			style = strong
		}
		lines = append(lines, style.Render(label))
	}
	return lipgloss.NewStyle().Width(m.railWidth()).Padding(0, 1).Render(strings.Join(lines, "\n"))
}

func (m *taskPage) header() string {
	strong := lipgloss.NewStyle().Foreground(m.palette.Foreground()).Bold(true)
	chrome := lipgloss.NewStyle().Foreground(m.palette.Chrome())
	lines := []string{strong.Width(m.formWidth()).Render(SafeText(m.task.Title))}
	if m.task.Description != "" {
		lines = append(lines, chrome.Width(m.formWidth()).Render(SafeText(m.task.Description)))
	}
	if m.railWidth() == 0 {
		for _, note := range m.setupNotes() {
			lines = append(lines, chrome.Width(m.formWidth()).Render(note))
		}
		if count := m.missingCount(); count > 0 {
			lines = append(lines, chrome.Render(fmt.Sprintf("%d inputs still needed", count)))
		}
	}
	return strings.Join(lines, "\n")
}

func (m *taskPage) View() string {
	body := m.header() + "\n\n"
	if m.task.SetupHint != "" {
		body += "Complete the setup before running.\nEnter or Esc to close."
	} else {
		body += m.form.View()
	}
	left := lipgloss.NewStyle().Width(m.formWidth()).Render(body)
	if m.railWidth() > 0 {
		left = lipgloss.JoinHorizontal(lipgloss.Top, left, "  ", m.rail())
	}
	return lipgloss.NewStyle().Padding(0, 1).Render(left)
}
