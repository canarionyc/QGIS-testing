# latex-new-project

Reusable modular LaTeX template supporting selective chapter compilation,
**LuaLaTeX Tagged PDF/UA-2** (with MathML-SE), **XeLaTeX PDF**, and responsive
**HTML5** ("Liquid Mode"-style reflow for mobile and desktop browsers).

## Structure

```text
latex-new-project/
|-- .latexmkrc                       # Root build config (default: LuaLaTeX)
|-- .gitignore                       # Ignores build/ and generated HTML5 outputs
|-- build.ps1                        # PowerShell build helper (PDF, HTML5, clean)
|-- master.tex                       # Main document + shared metadata
|-- preamble.sty                     # Shared packages and engine guards
|-- latex-new-project.code-workspace # VS Code workspace
|-- .vscode/settings.json            # LaTeX Workshop recipes
|-- bib/references.bib               # Unified bibliography (BibLaTeX + Biber)
|-- figures/
|   |-- diagram01.pdf                # Vector figure for PDF builds
|   |-- diagram01.svg                # Vector figure for HTML5 builds
|-- html/
|   |-- liquid.css                   # Mobile-first responsive stylesheet
|   |-- make4ht.cfg                  # TeX4ht HTML5 + SVG config
|   |-- make4ht.mk4                  # TeX4ht multi-pass + Biber build file
|   |-- make4ht/                     # Generated make4ht HTML5 output (ignored)
|   |-- pandoc/                      # Generated Pandoc HTML5 output (ignored)
|-- sections/
    |-- .latexmkrc                   # 2-line delegate to ../.latexmkrc
    |-- section01.tex                # Standalone + subfile chapter 1
    |-- section02.tex                # Standalone + subfile chapter 2
```

## Build Commands

Run from the `latex-new-project/` root:

| Target | Command | Output |
| --- | --- | --- |
| Full Tagged PDF/UA-2 (LuaLaTeX) | `latexmk` or `.\build.ps1 pdf` | `build/master.pdf` |
| Master + single section (`\includeonly`) | `.\build.ps1 only sections/section02.tex` | `build/master.pdf` + `sections/build/section02.pdf` |
| Standalone section (`subfiles`) | `latexmk sections/section01.tex` | `sections/build/section01.pdf` |
| Full PDF (XeLaTeX) | `latexmk -xelatex` or `.\build.ps1 xelatex` | `build/master.pdf` |
| Master + single section (XeLaTeX) | `.\build.ps1 only sections/section02.tex -Engine xelatex` | `build/master.pdf` + `sections/build/section02.pdf` |
| Watch & auto-rebuild | `latexmk -pvc sections/section01.tex` | Updates on save |
| HTML5 + MathML (make4ht) | `.\build.ps1 html` | `html/make4ht/master.html` |
| Single-file HTML5 (Pandoc) | `.\build.ps1 pandoc` | `html/pandoc/master.html` |
| All main targets | `.\build.ps1 all` | PDF + both HTML5 builds |
| Clean generated outputs | `.\build.ps1 clean` | Removes `build/` and HTML5 outputs |

## One-Click Run Icon & Keybindings (VS Code)

Open `latex-new-project.code-workspace` in VS Code (with **LaTeX Workshop**):

- **Green Run icon (`Build LaTeX project`)** in any `.tex` editor title bar runs
  `Master + Current Section (LuaLaTeX)` (`\includeonly` on the active file, or
  the full document when `master.tex` is active). The output is written to
  `build/master.pdf` and mirrored to `sections/build/<section>.pdf` so the
  **View PDF** icon beside it immediately opens the updated section.
- **`Ctrl+Shift+B`** runs the default build task (`LaTeX: Master + Current Section`).
- **Optional `F1`–`F12` section keybindings** — add to your user
  `keybindings.json` (*Preferences: Open Keyboard Shortcuts (JSON)*):

```json
[
  { "key": "f1",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 01", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f2",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 02", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f3",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 03", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f4",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 04", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f5",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 05", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f6",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 06", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f7",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 07", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f8",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 08", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f9",  "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 09", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f10", "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 10", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f11", "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 11", "when": "editorTextFocus && editorLangId == 'latex'" },
  { "key": "f12", "command": "workbench.action.tasks.runTask", "args": "LaTeX: Section 12", "when": "editorTextFocus && editorLangId == 'latex'" }
]
```

Scoping `"when"` to `editorLangId == 'latex'` keeps your existing `F1`–`F12`
shortcuts intact everywhere else.

## Viewing Notes

- **Acrobat Reflow (Desktop):** Open `build/master.pdf` built with LuaLaTeX
  and press `Ctrl+4` (*View -> Zoom -> Reflow*). Because `\DocumentMetadata`
  embeds native PDF/UA-2 structure tags and MathML-SE, Acrobat reflows locally
  with no 200-page / 10 MB Liquid Mode limit.
- **Chrome Desktop & Mobile (True Reflow):** Open `html/make4ht/master.html`
  (best LaTeX fidelity: cross-references, `biblatex`, MathML) or
  `html/pandoc/master.html` (single self-contained file with embedded SVG and
  CSS, easy to share or open on a phone).
- **Vector Graphics:** Include figures without a file extension
  (`\includegraphics{diagram01}`). PDF builds pick `diagram01.pdf`; HTML5
  builds pick `diagram01.svg`. Avoid creating PNG duplicates of SVG figures.
- **Cross-Chapter Refs in Standalone Builds:** Compile `master.tex` once
  first so `build/master.aux` exists. Standalone section builds pull global
  chapter/figure/equation numbers via `xr-hyper` + `\externaldocument`.
