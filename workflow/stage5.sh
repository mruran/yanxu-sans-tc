#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
py=.venv/bin/python
"$py" workflow/stage5/visual.py
"$py" workflow/stage5/bookfonts.py otf
"$py" workflow/stage5/bookfonts.py ttf
workflow/stage5/checker.sh
"$py" workflow/stage5/books.py
"$py" workflow/stage5/check_book_pages.py
"$py" workflow/stage5/demo.py
"$py" workflow/stage5/verify_site.py
"$py" workflow/stage5/validate_fonts.py
"$py" workflow/stage5/summary.py
