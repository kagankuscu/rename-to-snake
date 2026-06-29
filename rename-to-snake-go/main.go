package main

import (
	"fmt"
	"os"
	"path/filepath"

	"github.com/pterm/pterm"
	"github.com/spf13/cobra"
)

func main() {
	var dryRun bool
	var includeHidden bool

	rootCmd := &cobra.Command{
		Use:   "rename-to-snake [path]",
		Short: "Recursively rename files and folders to snake_case",
		Long: `Recursively rename files and folders inside PATH to snake_case.

Rules:
  • All characters lowercased
  • Spaces and dashes ( - ) replaced with underscores ( _ )
  • Consecutive underscores collapsed into one
  • Hidden entries (dot-files/folders) skipped by default`,

		Example: `  rename-to-snake ./my_project
  rename-to-snake ./my_project --dry-run
  rename-to-snake ./my_project --include-hidden`,
		Args: cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			root := args[0]
			absRoot, err := filepath.Abs(root)
			if err != nil {
				return fmt.Errorf("invalid path: %w", err)
			}

			info, err := os.Stat(absRoot)
			if err != nil {
				return fmt.Errorf("invalid path: %w", err)
			}
			if !info.IsDir() {
				return fmt.Errorf("'%s' is not a valid directory", absRoot)
			}

			modeText := "Live \u2014 files will be renamed"
			modeColor := pterm.FgGreen
			if dryRun {
				modeText = "Dry Run \u2014 no changes will be made"
				modeColor = pterm.FgYellow
			}
			hiddenText := "skipped"
			if includeHidden {
				hiddenText = "included"
			}

			pterm.DefaultBox.
				WithTitle(fmt.Sprintf("  %s  ", modeColor.Sprint("rename-to-snake"))).
				Printfln(
					"Path:   %s\nMode:   %s\nHidden: %s",
				pterm.Cyan(absRoot),
				modeText,
				hiddenText,
				)

			changes, err := walk(absRoot, includeHidden)
			if err != nil {
				return fmt.Errorf("walk error: %w", err)
			}

			if len(changes) == 0 {
				pterm.Success.Println("Everything is already snake_case. Nothing to rename.")
				return nil
			}

			buildTable(changes, dryRun)

			if dryRun {
				printSummary(len(changes), 0, true)
				return nil
			}

			renamed := 0
			skipped := 0
			for _, ch := range changes {
				newPath := filepath.Join(filepath.Dir(ch.OldPath), ch.NewName)
				if _, err := os.Stat(newPath); err == nil {
					pterm.Warning.Printfln("Skipping %s \u2192 %s (already exists)", ch.OldName, ch.NewName)
					skipped++
					continue
				}
				if err := os.Rename(ch.OldPath, newPath); err != nil {
					pterm.Error.Printfln("Failed to rename %s: %v", ch.OldName, err)
					skipped++
					continue
				}
				renamed++
			}

			printSummary(renamed, skipped, false)
			return nil
		},
	}

	rootCmd.Flags().BoolVarP(&dryRun, "dry-run", "n", false, "Preview changes without renaming anything")
	rootCmd.Flags().BoolVarP(&includeHidden, "include-hidden", "H", false, "Also process hidden files/folders (names starting with .)")

	if err := rootCmd.Execute(); err != nil {
		os.Exit(1)
	}
}

func buildTable(changes []Change, dryRun bool) {
	var folders, files []Change
	for _, ch := range changes {
		if ch.IsFile {
			files = append(files, ch)
		} else {
			folders = append(folders, ch)
		}
	}

	modeLabel := "RENAMED"
	if dryRun {
		modeLabel = "DRY RUN"
	}

	data := pterm.TableData{
		{"Type", "Before", "", "After"},
	}

	for _, f := range folders {
		data = append(data, []string{
			"dir",
			f.OldName,
			"\u2192",
			f.NewName,
		})
	}

	if len(folders) > 0 && len(files) > 0 {
		data = append(data, []string{"", "", "", ""})
	}

	for _, f := range files {
		data = append(data, []string{
			"file",
			f.OldName,
			"\u2192",
			f.NewName,
		})
	}

	s, err := pterm.DefaultTable.
		WithHasHeader().
		WithBoxed().
		WithData(data).
		Srender()
	if err != nil {
		_ = s
		pterm.DefaultTable.WithHasHeader().WithData(data).Render()
		return
	}

	pterm.DefaultBox.
		WithTitle(fmt.Sprintf("  %s  ", modeLabel)).
		Println(s)
}

func printSummary(renamed, skipped int, dryRun bool) {
	verb := "Renamed"
	color := pterm.FgGreen
	if dryRun {
		verb = "Would rename"
		color = pterm.FgYellow
	}

	msg := fmt.Sprintf(
		"%s %d item(s)   Skipped (collision): %d",
		color.Sprint(verb+":"),
		renamed,
		skipped,
	)

	pterm.DefaultBox.
		WithTitle(" Summary ").
		Println(msg)
}
