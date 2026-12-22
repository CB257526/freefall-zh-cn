PY ?= python3

.PHONY: help extract audit todo anchors strings stage payload install restore clean

help:
	@echo "make extract   scan ../freefall and seed missing dictionary keys (English identity)"
	@echo "make audit     static audit + anchor dry-run (no compile)"
	@echo "make todo      list untranslated keys by shard"
	@echo "make strings   build build/resources from dicts/zh-Hans"
	@echo "make stage     stage + inject into .staging/app (no compile)"
	@echo "make payload   inject + compile + package payload/<version>/ (needs Swift 6)"
	@echo "make install   patch an installed Freefall.app (./install.sh --app ...)"
	@echo "make restore   restore the official Freefall.app from .orig"
	@echo "make clean     remove .staging, build and audit report"

extract:
	$(PY) scripts/extract_strings.py --init-dicts

audit:
	$(PY) scripts/audit.py --anchors

todo:
	$(PY) scripts/audit.py --todo

anchors:
	$(PY) scripts/inject.py --dry-run

strings:
	$(PY) scripts/build_strings.py --out build/resources

stage:
	$(PY) scripts/inject.py

payload:
	./scripts/build_payload.sh

install:
	./install.sh $(ARGS)

restore:
	./restore.sh $(ARGS)

clean:
	rm -rf .staging build zh-cn/inventory/audit-report.json
