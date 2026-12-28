# project/.latexmkrc
use File::Path qw(make_path);

# --- Engine Selection ---
# 1 = pdflatex, 4 = lualatex (default: Tagged PDF/UA-2), 5 = xelatex
# Override anytime from CLI, e.g. `latexmk -xelatex`
$pdf_mode = 4;

# Apply flags consistently across whichever engine is active above
set_tex_cmds('-synctex=1 -interaction=nonstopmode -file-line-error %O %S');

# --- Multi-file & Directory Handling ---
# Default target when running bare `latexmk` in the project root
@default_files = ('master.tex');

# Switch into the target .tex file's directory before running TeX
# (required so `latexmk sections/section01.tex` resolves ../master.tex)
$do_cd = 1;

# Keep source directories clean using a relative downward build path.
# Avoids TeX's `openout_any = p` security error triggered by `../build`.
$out_dir = 'build';
$aux_dir = 'build';

# Ensure build/sections/ exists for \subfileinclude (\include) aux files
make_path("$out_dir/sections") if -d 'sections' && !-d "$out_dir/sections";

# --- Bibliography & Cleanup ---
# Run biber/bibtex automatically and remove .bbl files on `latexmk -C`
$bibtex_use = 2;

# Extra generated extensions to purge on `latexmk -c` / `-C`
$clean_ext .= ' synctex.gz run.xml bcf nav snm vrb';
