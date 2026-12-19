package tui

import (
	"strings"
	"testing"

	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/x/ansi"
	r10n "github.com/pruthivithejan/r10n"
)

func sampleLauncherEntries() []launcherEntry {
	return []launcherEntry{
		{id: "images", title: "Optimize images", description: "Convert to WebP", category: "Design", roles: []string{"design", "media"}},
		{id: "colors", title: "Convert CSS colors", description: "Convert to OKLCH", category: "Design", roles: []string{"design", "web"}},
		{id: "email", title: "Send personalized email", description: "Bulk SMTP mail", category: "Network", roles: []string{"network", "communication"}},
		{id: "sms", title: "Router SMS", description: "Read and send messages", category: "Network", roles: []string{"network", "router"}},
		{id: "contacts", title: "Generate contacts", description: "Build a contact list", category: "Utilities", roles: []string{"utilities", "people"}},
	}
}

func TestLauncherTreeShowsRolesThenExpandsAutomations(t *testing.T) {
	model := newLauncher(sampleLauncherEntries(), Preferences{ReducedMotion: true})
	initial := ansi.Strip(model.View())
	if strings.Contains(initial, "Design (2)") || strings.Contains(initial, "/images") {
		t.Fatalf("commands should be hidden until requested: %s", initial)
	}

	model = launcherKey(model, "/")
	opened := ansi.Strip(model.View())
	if !strings.Contains(opened, "▸ Design (2)") ||
		!strings.Contains(opened, "▸ Network (2)") ||
		!strings.Contains(opened, "▸ Utilities (1)") {
		t.Fatalf("slash should open the role tree: %s", opened)
	}
	if strings.Contains(opened, "/images") || strings.Contains(opened, "/sms") {
		t.Fatalf("automations should start collapsed under their role: %s", opened)
	}

	// Expanding Design with Enter reveals its automations and focuses the first child.
	model = launcherKey(model, "enter")
	expanded := ansi.Strip(model.View())
	if !strings.Contains(expanded, "▾ Design (2)") ||
		!strings.Contains(expanded, "├─ /images") ||
		!strings.Contains(expanded, "└─ /colors") {
		t.Fatalf("enter on a role should expand its tree branch: %s", expanded)
	}
	if strings.Contains(expanded, "/sms") {
		t.Fatalf("other roles should stay collapsed: %s", expanded)
	}

	// Move down to the second Design automation and open it.
	model = launcherKey(model, "down")
	model = launcherKey(model, "enter")
	if model.selected != "colors" {
		t.Fatalf("selected %q, expected colors", model.selected)
	}
}

func TestLauncherTreeRightAndLeftExpandAndCollapse(t *testing.T) {
	model := newLauncher(sampleLauncherEntries(), Preferences{})
	model = launcherKey(model, "/")
	// Right expands the focused role without leaving the group header.
	model = launcherKey(model, "right")
	if !strings.Contains(ansi.Strip(model.View()), "▾ Design (2)") {
		t.Fatalf("right should expand the focused role: %s", ansi.Strip(model.View()))
	}
	// Right again enters the first automation in the expanded role.
	model = launcherKey(model, "right")
	// Left from a child returns focus to the parent role.
	model = launcherKey(model, "left")
	if !strings.Contains(ansi.Strip(model.View()), "▾ Design (2)") {
		t.Fatalf("left from child should focus parent while keeping it expanded: %s", ansi.Strip(model.View()))
	}
	// Left on an expanded role collapses it.
	model = launcherKey(model, "left")
	collapsed := ansi.Strip(model.View())
	if !strings.Contains(collapsed, "▸ Design (2)") || strings.Contains(collapsed, "/images") {
		t.Fatalf("left on expanded role should collapse it: %s", collapsed)
	}
}

func TestLauncherSearchAutoExpandsMatchingRolesAndOpensFirstResult(t *testing.T) {
	model := newLauncher(sampleLauncherEntries(), Preferences{ReducedMotion: true})
	model = launcherKey(model, "/")
	model = launcherKey(model, "s")
	model = launcherKey(model, "m")
	model = launcherKey(model, "s")
	filtered := ansi.Strip(model.View())
	if !strings.Contains(filtered, "▾ Network (1)") || !strings.Contains(filtered, "└─ /sms") {
		t.Fatalf("search should auto-expand matching role and show /sms: %s", filtered)
	}
	if strings.Contains(filtered, "/contacts") || strings.Contains(filtered, "Design") {
		t.Fatalf("search should hide non-matching roles: %s", filtered)
	}
	model = launcherKey(model, "enter")
	if model.selected != "sms" {
		t.Fatalf("selected %q, expected sms", model.selected)
	}
}

func TestLauncherSearchMatchesRoleAndCategoryNames(t *testing.T) {
	model := newLauncher(sampleLauncherEntries(), Preferences{})
	for _, r := range "network" {
		model = launcherKey(model, string(r))
	}
	view := ansi.Strip(model.View())
	if !strings.Contains(view, "▾ Network (2)") || !strings.Contains(view, "/email") || !strings.Contains(view, "/sms") {
		t.Fatalf("searching by role name should show all automations in that role: %s", view)
	}
	if strings.Contains(view, "/images") {
		t.Fatalf("non-matching role shown: %s", view)
	}
	// Down moves directly to the second matching automation, skipping the group header.
	model = launcherKey(model, "down")
	model = launcherKey(model, "enter")
	if model.selected != "sms" {
		t.Fatalf("down and enter selected %q, expected sms", model.selected)
	}
}

func TestLauncherUnknownSearchAndEscapeClosing(t *testing.T) {
	model := newLauncher(sampleLauncherEntries(), Preferences{})
	model = launcherKey(model, "/")
	model = launcherKey(model, "x")
	model = launcherKey(model, "y")
	model = launcherKey(model, "z")
	model = launcherKey(model, "enter")
	if model.selected != "" || !strings.Contains(model.View(), "No matching") {
		t.Fatal("an unknown command should not run")
	}
	model = launcherKey(model, "esc")
	if strings.Contains(model.View(), "Automations") || model.input.Value() != "" {
		t.Fatal("escape should clear the search and close the menu")
	}
}

func launcherKey(model launcherModel, key string) launcherModel {
	var msg tea.KeyMsg
	switch key {
	case "enter":
		msg.Type = tea.KeyEnter
	case "up":
		msg.Type = tea.KeyUp
	case "down":
		msg.Type = tea.KeyDown
	case "left":
		msg.Type = tea.KeyLeft
	case "right":
		msg.Type = tea.KeyRight
	case "esc":
		msg.Type = tea.KeyEsc
	case "ctrl+c":
		msg.Type = tea.KeyCtrlC
	case "tab":
		msg.Type = tea.KeyTab
	default:
		msg.Type = tea.KeyRunes
		msg.Runes = []rune(key)
	}
	next, _ := model.Update(msg)
	return next.(launcherModel)
}

func TestLauncherHeaderShowsBrandLogoVersionAndField(t *testing.T) {
	model := newLauncher(nil, Preferences{})
	view := ansi.Strip(model.View())
	if !strings.Contains(view, "r10n") || !strings.Contains(view, "v"+r10n.Version) {
		t.Fatalf("header should show the brand and version: %s", view)
	}
	if !strings.Contains(view, `\__\`) {
		t.Fatalf("header should use the decoration pattern: %s", view)
	}
	if strings.Contains(view, "─") {
		t.Fatalf("header should not use horizontal rules: %s", view)
	}
	if !strings.Contains(view, "/ commands") || !strings.Contains(view, "ctrl+c quit") {
		t.Fatalf("home footer missing: %s", view)
	}
}

func TestLauncherTypingOpensFilteredDialog(t *testing.T) {
	model := newLauncher(sampleLauncherEntries(), Preferences{})
	model = launcherKey(model, "s")
	model = launcherKey(model, "m")
	view := ansi.Strip(model.View())
	if !strings.Contains(view, "Automations") || !strings.Contains(view, "/sms") {
		t.Fatalf("typing should open the filtered dialog: %s", view)
	}
	if strings.Contains(view, "/contacts") {
		t.Fatalf("typing should filter the dialog: %s", view)
	}
}

func TestLauncherCtrlCConfirmsQuit(t *testing.T) {
	model := newLauncher([]launcherEntry{{id: "sms", title: "Router SMS", category: "Network"}}, Preferences{})
	next, cmd := model.Update(tea.KeyMsg{Type: tea.KeyCtrlC})
	model = next.(launcherModel)
	if cmd != nil {
		t.Fatal("ctrl+c should ask before quitting")
	}
	if !strings.Contains(ansi.Strip(model.View()), "Are you sure you want to quit?") {
		t.Fatalf("quit confirmation missing: %s", ansi.Strip(model.View()))
	}
	next, _ = model.Update(tea.KeyMsg{Type: tea.KeyRunes, Runes: []rune("n")})
	if next.(launcherModel).confirmQuit {
		t.Fatal("n should cancel the quit dialog")
	}
	next, _ = model.Update(tea.KeyMsg{Type: tea.KeyCtrlC})
	model = next.(launcherModel)
	next, cmd = model.Update(tea.KeyMsg{Type: tea.KeyRight})
	model = next.(launcherModel)
	next, cmd = model.Update(tea.KeyMsg{Type: tea.KeyEnter})
	if cmd == nil {
		t.Fatal("enter on Yes should quit")
	}
}

func TestLauncherSlashOpensAndEscapeClosesDialog(t *testing.T) {
	model := newLauncher([]launcherEntry{{id: "contacts", title: "Create contacts", category: "Utilities"}}, Preferences{})
	opened := ansi.Strip(launcherKey(model, "/").View())
	if !strings.Contains(opened, "Automations") || !strings.Contains(opened, "╭") {
		t.Fatalf("slash should open the automation dialog: %s", opened)
	}
	if strings.Contains(opened, "/ commands") {
		t.Fatalf("dialog should replace the home input: %s", opened)
	}
	closed := ansi.Strip(launcherKey(launcherKey(model, "/"), "esc").View())
	if strings.Contains(closed, "Automations") {
		t.Fatalf("escape should close the dialog: %s", closed)
	}
}

func TestLauncherCompactHeaderFitsSmallTerminal(t *testing.T) {
	model := newLauncher(nil, Preferences{})
	next, _ := model.Update(tea.WindowSizeMsg{Width: 32, Height: 10})
	model = next.(launcherModel)
	view := ansi.Strip(model.View())
	if !strings.Contains(view, "r10n") || !strings.Contains(view, "v"+r10n.Version) {
		t.Fatalf("compact header should keep the brand and version: %s", view)
	}
}

func TestLauncherShowsRecentAutomations(t *testing.T) {
	model := newLauncher(sampleLauncherEntries(), Preferences{}, "images", "contacts")
	view := ansi.Strip(model.View())
	if !strings.Contains(view, "Recent") || !strings.Contains(view, "/images") || !strings.Contains(view, "/contacts") {
		t.Fatalf("recent automations missing: %s", view)
	}
	if strings.Contains(view, "/sms") {
		t.Fatalf("unused automation shown as recent: %s", view)
	}
}

func TestExitBannerPrintsPatternAndThanks(t *testing.T) {
	view := ansi.Strip(exitBanner(Preferences{}))
	if !strings.Contains(view, "Thanks for using r10n.") || !strings.Contains(view, `\__\`) {
		t.Fatalf("exit banner missing pattern or greeting: %s", view)
	}
}

func TestLauncherCtrlCTwiceQuits(t *testing.T) {
	model := newLauncher([]launcherEntry{{id: "sms", title: "Router SMS", category: "Network"}}, Preferences{})
	next, _ := model.Update(tea.KeyMsg{Type: tea.KeyCtrlC})
	model = next.(launcherModel)
	next, cmd := model.Update(tea.KeyMsg{Type: tea.KeyCtrlC})
	if cmd == nil {
		t.Fatal("a second ctrl+c should quit")
	}
}
