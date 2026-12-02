# =============================================================================
#  Machines That Learn and Act — build targets
#
#    make html          render the HTML site into build/html
#    make pdf           render every part to build/pdf/part-NN.pdf
#    make pdf PART=07   render one part only
#    make book          merge the part PDFs into one volume
#    make code          extract every tagged code block into code/
#    make check         run all quality gates (structure, refs, code, citations)
#    make numbers       verify quoted results against the listings that produce them
#    make report        per-chapter status dashboard
#    make all           code + html + pdf + book
#    make serve         preview the site at http://localhost:8000
#    make html-simple   render the plain-language edition into build/simple/html
#    make check-simple  run all quality gates against the plain-language edition
#    make numbers-simple  verify quoted results in the rewritten chapters
#    make serve-simple  preview the plain-language edition at http://localhost:8001
#    make clean         remove build output (keeps the render caches)
#    make distclean     remove build output and caches
# =============================================================================

PY      := .venv/bin/python
TOOLS   := tools
PART    ?=

.PHONY: all html pdf book code check numbers report serve clean distclean deps \
        html-simple check-simple numbers-simple serve-simple

all: code html pdf book

html:
	@$(PY) $(TOOLS)/build.py html

pdf:
ifeq ($(strip $(PART)),)
	@$(PY) $(TOOLS)/build.py pdf
else
	@$(PY) $(TOOLS)/build.py pdf --part $(PART)
endif

book:
	@$(PY) $(TOOLS)/build.py merge

code:
	@$(PY) $(TOOLS)/build.py code

check:
	@$(PY) $(TOOLS)/check.py

# Numbers quoted in each Practical Example must come from that chapter's
# own listings. Slow (it runs every tier-A listing), so it is separate.
numbers:
	@$(PY) $(TOOLS)/verify_numbers.py

report:
	@$(PY) $(TOOLS)/report.py

# ---------------------------------------------------------------------------
# Offline gates. These need only PyYAML and the stdlib, so they run before the
# Node toolchain exists — useful on a fresh clone and in CI's cheap stage.
# They are a SUBSET of `make check`: they do not render math or diagrams, so a
# clean run here says nothing about KaTeX or Mermaid. See BUILD.md.
# ---------------------------------------------------------------------------
.PHONY: offline offline-code offline-lint offline-tex offline-listings

offline: offline-lint offline-tex offline-code

offline-lint:
	@python $(TOOLS)/offline_check.py

offline-tex:
	@python $(TOOLS)/audit_tex.py

offline-code:
	@python $(TOOLS)/extract_code.py .

# Execute one chapter's tier-A listings: make offline-listings DOC=src/.../ch233-*.md
offline-listings:
	@test -n "$(DOC)" || (echo "usage: make offline-listings DOC=src/part-28-research/ch233-scaling-revisited.md" && exit 1)
	@python $(TOOLS)/run_listings.py $(DOC)

# Render, check, and build one part end to end — the per-part workflow.
part:
	@test -n "$(PART)" || (echo "usage: make part PART=07" && exit 1)
	@$(PY) $(TOOLS)/build.py code
	@$(PY) $(TOOLS)/check.py --part $(PART)
	@$(PY) $(TOOLS)/build.py html
	@$(PY) $(TOOLS)/build.py pdf --part $(PART)

serve: html
	@echo "http://localhost:8000/"
	@cd build/html && ../../$(PY) -m http.server 8000

# Plain-language edition: src-simple/ overrides src/ file by file
# (see tools/bookdata.py and src-simple/STYLE.md).
html-simple:
	@EDITION=simple $(PY) $(TOOLS)/build.py html

check-simple:
	@EDITION=simple $(PY) $(TOOLS)/check.py

numbers-simple:
	@EDITION=simple $(PY) $(TOOLS)/verify_numbers.py

serve-simple: html-simple
	@echo "http://localhost:8001/"
	@cd build/simple/html && ../../../$(PY) -m http.server 8001

deps:
	@$(PY) -m pip install -q -r requirements.txt
	@PUPPETEER_SKIP_DOWNLOAD=1 npm install --no-audit --no-fund

clean:
	@rm -rf build/html build/pdf build/simple
	@echo "removed build/html, build/pdf and build/simple (caches kept)"

distclean: clean
	@rm -rf build/cache
	@echo "removed render caches"
