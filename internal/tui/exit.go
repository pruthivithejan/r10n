package tui

import (
	"strings"

	"github.com/charmbracelet/lipgloss"
	"github.com/charmbracelet/x/ansi"
	r10n "github.com/pruthivithejan/r10n"
	"github.com/pruthivithejan/r10n/internal/brand"
)

// brandLogoRows builds the framed wordmark lines shared by the launcher header and exit banner.
func brandLogoRows(palette brand.Palette, contentWidth int) []string {
	banner := strings.Split(palette.Banner(false), "\n")
	logoWidth := 0
	for _, line := range banner {
		logoWidth = max(logoWidth, ansi.StringWidth(line))
	}
	const sideWidth = 6
	rightWidth := contentWidth - sideWidth*2 - logoWidth - 2
	if contentWidth < logoWidth || rightWidth < 1 {
		return nil
	}
	rows := make([]string, 0, len(banner))
	for index, line := range banner {
		logo := lipgloss.PlaceHorizontal(logoWidth, lipgloss.Center, line)
		rows = append(rows,
			hatch(palette, sideWidth, index)+" "+logo+" "+hatch(palette, rightWidth, index),
		)
	}
	return rows
}

// exitBanner is the quiet brand block printed once the launcher closes.
func exitBanner(prefs Preferences) string {
	strong := lipgloss.NewStyle().Foreground(prefs.Palette.Foreground()).Bold(true)
	chrome := lipgloss.NewStyle().Foreground(prefs.Palette.Chrome())
	const width = 68
	name := strong.Render("r10n")
	version := chrome.Render("v" + r10n.Version)
	gap := width - ansi.StringWidth(name) - ansi.StringWidth(version) - 2

	rows := []string{name + " " + hatch(prefs.Palette, max(1, gap), 0) + " " + version}
	rows = append(rows, brandLogoRows(prefs.Palette, width)...)
	rows = append(rows, hatch(prefs.Palette, width, 0), "")
	rows = append(rows, "  "+chrome.Render("Thanks for using r10n."))
	return lipgloss.NewStyle().Padding(0, 1).Render(strings.Join(rows, "\n"))
}
