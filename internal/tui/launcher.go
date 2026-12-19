package tui

import (
	"context"
	"fmt"
	"os"
	"strings"

	"github.com/charmbracelet/bubbles/cursor"
	"github.com/charmbracelet/bubbles/textinput"
	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/lipgloss"
	"github.com/charmbracelet/x/ansi"
	r10n "github.com/pruthivithejan/r10n"
	"github.com/pruthivithejan/r10n/internal/brand"
)

// LauncherCommand adds a native interactive workflow to the automation launcher.
// Registry automations remain the source of truth for schema-driven tasks.
type LauncherCommand struct {
	ID, Title, Description, Category string
	Roles                            []string
	Run                              func(context.Context) error
}

type launcherEntry struct {
	id, title, description, category string
	roles                            []string
}

type categoryGroup struct {
	name        string
	description string
	entries     []launcherEntry
}

type treeRow struct {
	isGroup     bool
	category    string
	description string
	count       int
	expanded    bool
	entry       launcherEntry
	last        bool
}

var categoryDescriptions = map[string]string{
	"Design":    "Images, logos, video, colors, and fonts",
	"Documents": "PDF templates and Markdown publishing",
	"Network":   "Email delivery and router SMS",
	"Utilities": "Contacts, batch rename, and CSV checks",
}

func entryCategory(category string) string {
	if trimmed := strings.TrimSpace(category); trimmed != "" {
		return trimmed
	}
	return "Utilities"
}

func groupEntries(entries []launcherEntry) []categoryGroup {
	order := make([]string, 0, 4)
	byCategory := map[string][]launcherEntry{}
	for _, entry := range entries {
		cat := entryCategory(entry.category)
		if _, exists := byCategory[cat]; !exists {
			order = append(order, cat)
		}
		byCategory[cat] = append(byCategory[cat], entry)
	}
	groups := make([]categoryGroup, 0, len(order))
	for _, name := range order {
		groups = append(groups, categoryGroup{
			name:        name,
			description: categoryDescriptions[name],
			entries:     byCategory[name],
		})
	}
	return groups
}

type launcherModel struct {
	entries     []launcherEntry
	recent      []string
	expanded    map[string]bool
	input       textinput.Model
	palette     brand.Palette
	width       int
	height      int
	active      int
	selected    string
	message     string
	dialog      bool
	confirmQuit bool
	quitChoice  int
}

func newLauncher(entries []launcherEntry, prefs Preferences, recent ...string) launcherModel {
	input := textinput.New()
	input.Prompt = "› "
	input.CharLimit = 128
	chrome := lipgloss.NewStyle().Foreground(prefs.Palette.Chrome())
	input.PromptStyle = chrome
	input.PlaceholderStyle = chrome
	input.TextStyle = lipgloss.NewStyle().Foreground(prefs.Palette.Foreground())
	input.Cursor.Style = lipgloss.NewStyle().Foreground(brand.FocusAccent())
	input.Focus()
	// A steady cursor avoids distracting animation and respects reduced motion.
	input.Cursor.SetMode(cursor.CursorStatic)
	return launcherModel{
		entries:  entries,
		recent:   recent,
		expanded: map[string]bool{},
		input:    input,
		palette:  prefs.Palette,
		width:    80,
		height:   24,
	}
}

func (m launcherModel) Init() tea.Cmd { return nil }

// hatch paints the \__\ decoration used around the wordmark.
func hatch(palette brand.Palette, width, row int) string {
	if width <= 0 {
		return ""
	}
	const unit = `\__\ `
	repeats := width/len(unit) + 2
	line := strings.Repeat(" ", row%len(unit)) + strings.Repeat(unit, repeats)
	return lipgloss.NewStyle().Foreground(palette.Accent()).Render(ansi.Truncate(line, width, ""))
}

// currentLocation returns the working directory with the home prefix shortened.
func currentLocation() string {
	directory, err := os.Getwd()
	if err != nil {
		return ""
	}
	home, err := os.UserHomeDir()
	if err == nil && home != "" && strings.HasPrefix(directory, home) {
		directory = "~" + strings.TrimPrefix(directory, home)
	}
	return directory
}

func (m launcherModel) searchQuery() string {
	query := strings.ToLower(strings.TrimSpace(m.input.Value()))
	return strings.TrimSpace(strings.TrimPrefix(query, "/"))
}

func (m launcherModel) treeRows() []treeRow {
	if !m.dialog {
		return nil
	}
	query := m.searchQuery()
	var filtered []launcherEntry
	for _, entry := range m.entries {
		if query == "" {
			filtered = append(filtered, entry)
			continue
		}
		haystack := strings.ToLower(
			entry.id + " " + entry.title + " " + entry.description + " " +
				entryCategory(entry.category) + " " + strings.Join(entry.roles, " "),
		)
		if strings.Contains(haystack, query) {
			filtered = append(filtered, entry)
		}
	}
	groups := groupEntries(filtered)
	rows := make([]treeRow, 0, len(groups)+len(filtered))
	for _, group := range groups {
		expanded := query != "" || m.expanded[group.name]
		rows = append(rows, treeRow{
			isGroup:     true,
			category:    group.name,
			description: group.description,
			count:       len(group.entries),
			expanded:    expanded,
		})
		if expanded {
			for index, entry := range group.entries {
				rows = append(rows, treeRow{
					category: group.name,
					entry:    entry,
					last:     index == len(group.entries)-1,
				})
			}
		}
	}
	return rows
}

func (m launcherModel) isSelectable(rows []treeRow, index int) bool {
	if index < 0 || index >= len(rows) {
		return false
	}
	if m.searchQuery() != "" {
		return !rows[index].isGroup
	}
	return true
}

func (m launcherModel) firstSelectable(rows []treeRow) int {
	for i := range rows {
		if m.isSelectable(rows, i) {
			return i
		}
	}
	return 0
}

func (m launcherModel) moveActive(rows []treeRow, delta int) int {
	if len(rows) == 0 {
		return 0
	}
	next := m.active + delta
	for next >= 0 && next < len(rows) {
		if m.isSelectable(rows, next) {
			return next
		}
		next += delta
	}
	return m.active
}

func (m launcherModel) withExpanded(category string, open bool) launcherModel {
	next := make(map[string]bool, len(m.expanded)+1)
	for k, v := range m.expanded {
		next[k] = v
	}
	if open {
		next[category] = true
	} else {
		delete(next, category)
	}
	m.expanded = next
	return m
}

func (m launcherModel) recentEntries() []launcherEntry {
	recent := make([]launcherEntry, 0, 5)
	seen := map[string]bool{}
	for _, id := range m.recent {
		if seen[id] {
			continue
		}
		for _, entry := range m.entries {
			if entry.id == id {
				recent = append(recent, entry)
				seen[id] = true
				break
			}
		}
		if len(recent) == 5 {
			break
		}
	}
	return recent
}

func (m launcherModel) openDialog(query string) launcherModel {
	m.dialog = true
	m.input.SetValue(query)
	m.message = ""
	m.active = m.firstSelectable(m.treeRows())
	return m
}

func (m launcherModel) closeDialog() launcherModel {
	m.dialog = false
	m.input.SetValue("")
	m.expanded = map[string]bool{}
	m.active, m.message = 0, ""
	return m
}

func (m launcherModel) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.WindowSizeMsg:
		m.width, m.height = msg.Width, msg.Height
		m.input.Width = max(1, m.dialogWidth()-8)
		return m, nil
	case tea.KeyMsg:
		if m.confirmQuit {
			switch msg.String() {
			case "ctrl+c", "ctrl+d", "y":
				return m, tea.Quit
			case "n", "esc":
				m.confirmQuit = false
				return m, nil
			case "left", "shift+tab", "h":
				m.quitChoice = 0
				return m, nil
			case "right", "tab", "l":
				m.quitChoice = 1
				return m, nil
			case "enter":
				if m.quitChoice == 1 {
					return m, tea.Quit
				}
				m.confirmQuit = false
				return m, nil
			}
			return m, nil
		}
		switch msg.String() {
		case "ctrl+c", "ctrl+d":
			m.confirmQuit, m.quitChoice = true, 0
			return m, nil
		}
		if !m.dialog {
			switch msg.String() {
			case "/", "ctrl+p":
				return m.openDialog(""), nil
			case "esc":
				m.message = ""
				return m, nil
			}
			if msg.Type == tea.KeyRunes && len(msg.Runes) > 0 {
				return m.openDialog(string(msg.Runes)), nil
			}
			return m, nil
		}
		rows := m.treeRows()
		searching := m.searchQuery() != ""
		switch msg.String() {
		case "esc":
			return m.closeDialog(), nil
		case "up", "shift+tab":
			m.active = m.moveActive(rows, -1)
			return m, nil
		case "down", "tab":
			m.active = m.moveActive(rows, 1)
			return m, nil
		case "right":
			if !searching && len(rows) > 0 {
				idx := min(m.active, len(rows)-1)
				row := rows[idx]
				if row.isGroup {
					if !row.expanded {
						m = m.withExpanded(row.category, true)
					} else if idx+1 < len(rows) && !rows[idx+1].isGroup {
						m.active = idx + 1
					}
					return m, nil
				}
			}
		case "left":
			if !searching && len(rows) > 0 {
				idx := min(m.active, len(rows)-1)
				row := rows[idx]
				if row.isGroup {
					if row.expanded {
						m = m.withExpanded(row.category, false)
					}
					return m, nil
				}
				for parent := idx - 1; parent >= 0; parent-- {
					if rows[parent].isGroup && rows[parent].category == row.category {
						m.active = parent
						break
					}
				}
				return m, nil
			}
		case "enter":
			if len(rows) == 0 {
				m.message = "No matching automations. Try another search."
				return m, nil
			}
			idx := min(m.active, len(rows)-1)
			row := rows[idx]
			if row.isGroup {
				if row.expanded {
					m = m.withExpanded(row.category, false)
				} else {
					m = m.withExpanded(row.category, true)
					updated := m.treeRows()
					if idx+1 < len(updated) && !updated[idx+1].isGroup {
						m.active = idx + 1
					}
				}
				return m, nil
			}
			m.selected = row.entry.id
			return m, tea.Quit
		}
	}
	previous := m.input.Value()
	var cmd tea.Cmd
	m.input, cmd = m.input.Update(msg)
	if m.dialog && m.input.Value() != previous {
		m.message = ""
		m.active = m.firstSelectable(m.treeRows())
	}
	return m, cmd
}

func (m launcherModel) dialogWidth() int {
	return min(m.width, min(72, max(24, m.width-6)))
}

func (m launcherModel) header(width int) string {
	strong := lipgloss.NewStyle().Foreground(m.palette.Foreground()).Bold(true)
	chrome := lipgloss.NewStyle().Foreground(m.palette.Chrome())
	contentWidth := max(1, width-2)
	name := strong.Render("r10n")
	version := chrome.Render("v" + r10n.Version)
	gap := contentWidth - lipgloss.Width(name) - lipgloss.Width(version) - 2
	if gap < 1 {
		return lipgloss.NewStyle().Padding(0, 1).Render(name + " " + version)
	}
	rows := []string{name + " " + hatch(m.palette, gap, 0) + " " + version}
	if m.height >= 14 {
		rows = append(rows, brandLogoRows(m.palette, contentWidth)...)
	}
	location := ansi.Truncate(currentLocation(), max(1, contentWidth-8), "…")
	fill := max(1, contentWidth-lipgloss.Width(location)-1)
	rows = append(rows, chrome.Render(location)+" "+hatch(m.palette, fill, 0))
	return lipgloss.NewStyle().Padding(0, 1).Render(lipgloss.JoinVertical(lipgloss.Left, rows...))
}

func (m launcherModel) columns(contentWidth int) string {
	width := min(44, max(16, contentWidth/2))
	lines := []string{
		lipgloss.PlaceHorizontal(contentWidth, lipgloss.Center, hatch(m.palette, width, 0)),
		lipgloss.PlaceHorizontal(contentWidth, lipgloss.Center, hatch(m.palette, width, 1)),
	}
	return strings.Join(lines, "\n")
}

func (m launcherModel) homeBody(width, height int) string {
	chrome := lipgloss.NewStyle().Foreground(m.palette.Chrome())
	accent := lipgloss.NewStyle().Foreground(m.palette.Accent())
	foreground := lipgloss.NewStyle().Foreground(m.palette.Foreground())
	contentWidth := max(1, width-2)

	input := m.input
	input.Width = max(1, contentWidth-2)
	footer := lipgloss.NewStyle().
		Width(contentWidth).
		Align(lipgloss.Center).
		Render(chrome.Render("/ commands  ·  ctrl+c quit"))

	parts := []string{}
	if entries := m.recentEntries(); len(entries) > 0 && height >= 10 {
		idWidth := 0
		for _, entry := range entries {
			idWidth = max(idWidth, ansi.StringWidth("/"+SafeText(entry.id)))
		}
		idWidth = min(idWidth, 18)
		lines := []string{chrome.Render("Recent")}
		for _, entry := range entries {
			name := ansi.Truncate("/"+SafeText(entry.id), idWidth, "…")
			line := "  " + accent.Render("●") + " " +
				chrome.Render(lipgloss.NewStyle().Width(idWidth).Render(name)) +
				"  " + foreground.Render(SafeText(entry.title))
			lines = append(lines, line)
		}
		block := lipgloss.PlaceHorizontal(contentWidth, lipgloss.Center, strings.Join(lines, "\n"))
		parts = append(parts, block, "")
	}
	parts = append(parts, input.View(), "")
	if height >= 14 {
		parts = append(parts, m.columns(contentWidth), "")
	}
	parts = append(parts, footer)
	bottom := lipgloss.NewStyle().Padding(0, 1).Render(
		lipgloss.JoinVertical(lipgloss.Left, parts...),
	)
	gap := max(1, height-lipgloss.Height(bottom))
	return strings.Repeat("\n", gap) + bottom
}

func (m launcherModel) dialogView(width, height int) string {
	chrome := lipgloss.NewStyle().Foreground(m.palette.Chrome())
	strong := lipgloss.NewStyle().Foreground(m.palette.Foreground()).Bold(true)
	accent := lipgloss.NewStyle().Foreground(m.palette.Accent()).Bold(true)
	selectedStyle := lipgloss.NewStyle().
		Background(m.palette.Accent()).
		Foreground(m.palette.OnAccent()).
		Bold(true)
	innerWidth := max(10, m.dialogWidth()-4)
	m.input.Width = max(8, innerWidth-4)

	var content strings.Builder
	title := accent.Render("Automations")
	fill := innerWidth - lipgloss.Width(title) - 1
	if fill > 0 {
		title += " " + hatch(m.palette, fill, 0)
	}
	content.WriteString(title)
	content.WriteString("\n")
	content.WriteString(m.input.View())
	content.WriteString("\n\n")

	rows := m.treeRows()
	searching := m.searchQuery() != ""
	if len(rows) == 0 {
		content.WriteString(chrome.Render("No matching automations."))
	} else {
		idWidth := 0
		for _, row := range rows {
			if !row.isGroup {
				idWidth = max(idWidth, ansi.StringWidth("/"+SafeText(row.entry.id)))
			}
		}
		idWidth = min(idWidth, 16)
		limit := max(1, min(11, height-8))
		active := min(m.active, len(rows)-1)
		start := max(0, active-limit+1)
		if start > 0 && !rows[start].isGroup && start-1 >= 0 && rows[start-1].isGroup && active-start+1 < limit {
			start--
		}
		end := min(len(rows), start+limit)
		for index := start; index < end; index++ {
			row := rows[index]
			focused := index == active && m.isSelectable(rows, index)
			prefix := "  "
			if focused {
				prefix = "❯ "
			}
			if row.isGroup {
				marker := "▸"
				if row.expanded {
					marker = "▾"
				}
				label := fmt.Sprintf("%s %s (%d)", marker, SafeText(row.category), row.count)
				if focused {
					plain := prefix + label
					if !row.expanded && row.description != "" && innerWidth >= 46 {
						plain += "  " + SafeText(row.description)
					}
					content.WriteString(selectedStyle.Width(innerWidth).Render(ansi.Truncate(plain, innerWidth, "…")))
				} else {
					line := prefix + accent.Render(marker) + " " + strong.Render(SafeText(row.category)) +
						" " + chrome.Render(fmt.Sprintf("(%d)", row.count))
					if !row.expanded && row.description != "" && innerWidth >= 46 {
						line += "  " + chrome.Render(SafeText(row.description))
					}
					content.WriteString(ansi.Truncate(line, innerWidth, "…"))
				}
			} else {
				branch := "├─ "
				if row.last {
					branch = "└─ "
				}
				name := ansi.Truncate("/"+SafeText(row.entry.id), idWidth, "…")
				if focused {
					plain := prefix + "  " + branch + fmt.Sprintf("%-*s", idWidth, name) + "  " + SafeText(row.entry.title)
					if innerWidth >= 60 {
						plain += "  " + SafeText(row.entry.description)
					}
					content.WriteString(selectedStyle.Width(innerWidth).Render(ansi.Truncate(plain, innerWidth, "…")))
				} else {
					line := prefix + "  " + chrome.Render(branch+fmt.Sprintf("%-*s", idWidth, name)) +
						"  " + strong.Render(SafeText(row.entry.title))
					if innerWidth >= 60 {
						line += "  " + chrome.Render(SafeText(row.entry.description))
					}
					content.WriteString(ansi.Truncate(line, innerWidth, "…"))
				}
			}
			content.WriteString("\n")
		}
		if len(rows) > limit {
			content.WriteString(chrome.Render(fmt.Sprintf("%d of %d items", active+1, len(rows))))
			content.WriteString("\n")
		}
	}
	if m.message != "" {
		content.WriteString("\n")
		content.WriteString(chrome.Render(m.message))
	}
	content.WriteString("\n")
	dialogHelp := "↑/↓ move  ·  →/enter expand  ·  ← collapse  ·  esc close"
	if searching {
		dialogHelp = "↑/↓ choose  ·  enter open  ·  esc close"
	}
	if innerWidth < 56 {
		if searching {
			dialogHelp = "↑/↓  ·  enter  ·  esc"
		} else {
			dialogHelp = "↑/↓ · →/← · enter · esc"
		}
	}
	content.WriteString(lipgloss.NewStyle().Width(innerWidth).Align(lipgloss.Center).Render(chrome.Render(dialogHelp)))

	dialog := lipgloss.NewStyle().
		Border(lipgloss.RoundedBorder()).
		BorderForeground(m.palette.Accent()).
		Padding(0, 1).
		Width(m.dialogWidth()).
		Render(content.String())
	return lipgloss.Place(width, max(1, height), lipgloss.Center, lipgloss.Center, dialog)
}

func (m launcherModel) quitButton(label string, selected bool) string {
	style := lipgloss.NewStyle().Padding(0, 1).Width(6).Align(lipgloss.Center)
	if selected {
		style = style.
			Background(m.palette.Accent()).
			Foreground(m.palette.OnAccent()).
			Bold(true)
	} else {
		style = style.
			Background(m.palette.Panel()).
			Foreground(m.palette.Foreground())
	}
	return style.Render(label)
}

func (m launcherModel) quitView(width, height int) string {
	chrome := lipgloss.NewStyle().Foreground(m.palette.Chrome())
	strong := lipgloss.NewStyle().Foreground(m.palette.Foreground()).Bold(true)
	boxWidth := min(48, max(28, width-8))
	innerWidth := max(20, boxWidth-4)

	no := m.quitButton("No", m.quitChoice == 0)
	yes := m.quitButton("Yes", m.quitChoice == 1)
	buttons := lipgloss.PlaceHorizontal(innerWidth, lipgloss.Center, no+"  "+yes)
	title := "Are you sure you want to quit?"
	hints := []string{"To quit without confirmation", "press ctrl+c twice."}
	if innerWidth < 40 {
		title = "Quit r10n?"
		hints = []string{"ctrl+c twice to quit."}
	}
	helpLines := make([]string, 0, len(hints))
	for _, hint := range hints {
		helpLines = append(helpLines, lipgloss.PlaceHorizontal(innerWidth, lipgloss.Center, chrome.Render(hint)))
	}
	content := lipgloss.JoinVertical(
		lipgloss.Left,
		lipgloss.PlaceHorizontal(innerWidth, lipgloss.Center, strong.Render(title)),
		"",
		buttons,
		"",
		lipgloss.JoinVertical(lipgloss.Left, helpLines...),
	)
	dialog := lipgloss.NewStyle().
		Border(lipgloss.RoundedBorder()).
		BorderForeground(m.palette.Accent()).
		Padding(0, 1).
		Width(boxWidth).
		Render(content)
	return lipgloss.Place(width, max(1, height), lipgloss.Center, lipgloss.Center, dialog)
}

func (m launcherModel) View() string {
	width := max(1, m.width)
	header := m.header(width)
	bodyHeight := max(1, m.height-lipgloss.Height(header)-1)
	body := m.homeBody(width, bodyHeight)
	if m.dialog {
		body = m.dialogView(width, bodyHeight)
	}
	if m.confirmQuit {
		body = m.quitView(width, bodyHeight)
	}
	return header + "\n" + body
}
