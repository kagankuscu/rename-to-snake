package main

import (
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
)

type Change struct {
	OldPath string
	OldName string
	NewName string
	IsFile  bool
}

func toSnakeCase(name string) string {
	name = strings.ToLower(name)
	re := regexp.MustCompile(`[\s\-]+`)
	name = re.ReplaceAllString(name, "_")
	re2 := regexp.MustCompile(`_+`)
	name = re2.ReplaceAllString(name, "_")
	name = strings.Trim(name, "_")
	return name
}

func needsRename(name string) bool {
	return name != toSnakeCase(name)
}

func isHidden(name string) bool {
	return strings.HasPrefix(name, ".")
}

func computeNewName(oldName string, isFile bool) string {
	if isFile {
		ext := filepath.Ext(oldName)
		stem := strings.TrimSuffix(oldName, ext)
		return toSnakeCase(stem) + strings.ToLower(ext)
	}
	return toSnakeCase(oldName)
}

func hasHiddenComponent(relPath string) bool {
	return slices.ContainsFunc(strings.Split(relPath, string(filepath.Separator)), isHidden)
}

func walk(root string, includeHidden bool) ([]Change, error) {
	var items []Change

	err := filepath.WalkDir(root, func(path string, d os.DirEntry, err error) error {
		if err != nil {
			return err
		}

		relPath, _ := filepath.Rel(root, path)
		if relPath == "." {
			return nil
		}

		if !includeHidden && hasHiddenComponent(relPath) {
			if d.IsDir() {
				return filepath.SkipDir
			}
			return nil
		}

		newName := computeNewName(d.Name(), !d.IsDir())
		if newName != d.Name() {
			items = append(items, Change{
				OldPath: path,
				OldName: d.Name(),
				NewName: newName,
				IsFile:  !d.IsDir(),
			})
		}

		return nil
	})
	if err != nil {
		return nil, err
	}

	for i, j := 0, len(items)-1; i < j; i, j = i+1, j-1 {
		items[i], items[j] = items[j], items[i]
	}

	return items, nil
}
