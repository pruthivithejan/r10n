package tui

import (
	"bufio"
	"bytes"
	"os"
	"path/filepath"
	"strings"
	"testing"

	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/x/ansi"
	"github.com/pruthivithejan/r10n/internal/backend"
)

func TestTaskPageShowsBrandRailAndForm(t *testing.T) {
	task := backend.Automation{
		ID:          "demo",
		Title:       "Demo automation",
		Description: "Does something useful.",
		FieldOrder:  []string{"name"},
		InputSchema: backend.Schema{
			Properties: map[string]backend.Field{"name": {Type: "string", Title: "Name"}},
			Required:   []string{"name"},
		},
	}
	page, err := newTaskPage(task, Preferences{})
	if err != nil {
		t.Fatal(err)
	}
	page.resize(100, 30)
	_ = page.Init()

	view := ansi.Strip(page.View())
	for _, want := range []string{"r10n", "Demo automation", "Does something useful.", "Step 1/1", "! 1. Name"} {
		if !strings.Contains(view, want) {
			t.Fatalf("task page missing %q: %s", want, view)
		}
	}
}

func TestTaskPageSelectsInputFromWorkingDirectory(t *testing.T) {
	root := t.TempDir()
	t.Chdir(root)
	if err := os.Mkdir("assets", 0700); err != nil {
		t.Fatal(err)
	}
	for _, path := range []string{"unrelated.txt", "assets/source image.PNG"} {
		if err := os.WriteFile(path, nil, 0600); err != nil {
			t.Fatal(err)
		}
	}
	task := backend.Automation{
		Title: "Choose an image", FieldOrder: []string{"image"},
		InputSchema: backend.Schema{
			Properties: map[string]backend.Field{"image": {Type: "string", Title: "Source image", Widget: backend.FileWidget, Extensions: []string{".png"}}},
			Required:   []string{"image"},
		},
	}
	page, err := newTaskPage(task, Preferences{})
	if err != nil {
		t.Fatal(err)
	}
	page.resize(100, 30)
	_ = page.Init()
	view := ansi.Strip(page.View())
	if !strings.Contains(view, "assets/") || strings.Contains(view, "unrelated.txt") || !strings.Contains(view, "! 1. Source image") {
		t.Fatalf("expected the browser and the missing input in the sidebar:\n%s", view)
	}

	// Move past the parent folder and open the assets folder.
	page.Update(tea.KeyMsg{Type: tea.KeyDown})
	page.Update(tea.KeyMsg{Type: tea.KeyEnter})
	if view = ansi.Strip(page.View()); !strings.Contains(view, "source image.PNG") {
		t.Fatalf("expected the matching image in the nested folder:\n%s", view)
	}
	page.Update(tea.KeyMsg{Type: tea.KeyEnter})

	payload, err := page.inputs.collect()
	if err != nil || payload["image"] != filepath.Join(root, "assets", "source image.PNG") {
		t.Fatalf("picked %v, error %v", payload, err)
	}
	if view = ansi.Strip(page.View()); !strings.Contains(view, "Inputs ready") {
		t.Fatalf("sidebar did not update after selecting the file:\n%s", view)
	}

	// The linear menu navigates the same folder and selects the same input.
	_, inputs, err := inputForm(task)
	if err != nil {
		t.Fatal(err)
	}
	var output bytes.Buffer
	if err := inputs.promptAccessibleInput(&output, bufio.NewReader(strings.NewReader("2\n1\n")), "image"); err != nil {
		t.Fatal(err)
	}
	linear, err := inputs.collect()
	if err != nil || linear["image"] != payload["image"] || strings.Contains(output.String(), "unrelated.txt") {
		t.Fatalf("linear picker chose %v, error %v, prompts %s", linear, err, output.String())
	}
}

func TestTaskPageShowsHowToSetUpMissingProfile(t *testing.T) {
	task := backend.Automation{
		Title: "Fill PDF templates", FieldOrder: []string{"profile"},
		SetupHint: "Create a PDF profile with r10n configure.",
		InputSchema: backend.Schema{Properties: map[string]backend.Field{
			"profile": {Type: "string", Title: "PDF profile", Widget: backend.ProfileWidget, Default: "default"},
		}},
	}
	page, err := newTaskPage(task, Preferences{})
	if err != nil {
		t.Fatal(err)
	}
	for _, width := range []int{42, 100} {
		page.resize(width, 24)
		view := ansi.Strip(page.View())
		if !strings.Contains(strings.Join(strings.Fields(view), " "), "r10n configure") {
			t.Fatalf("width %d hides the setup command:\n%s", width, view)
		}
		for _, line := range strings.Split(view, "\n") {
			if ansi.StringWidth(line) > width {
				t.Fatalf("width %d: line extends past terminal: %q", width, line)
			}
		}
	}
}
