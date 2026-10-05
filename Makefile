MODEL ?= sonnet
N ?= 5
ROUND ?= $(shell date +%Y%m%d)
export HF_SKILLS_DIR ?= $(HOME)/projects/higgsfield-skills

.PHONY: capture fixtures selfcheck satisfiable smoke round heldout grade drift clean

capture:               ## capture the real catalog (needs `higgsfield auth login` + `workspace set`); no credits
	bash tools/capture.sh
	python3 tools/normalize_capture.py

fixtures:              ## rebuild fixtures from the existing capture, and the ad video
	python3 tools/normalize_capture.py
	python3 tools/make_ad_fixture.py

selfcheck:             ## exercise the fake CLI + grader + every scenario's rules (free, no model)
	bash tools/selfcheck.sh
	python3 tools/satisfiable.py

satisfiable:           ## prove each scenario's rules CAN pass, on synthesized ideal call logs
	python3 tools/satisfiable.py

smoke:                 ## one real run of scenario 1 (costs model tokens)
	python3 run.py 1 --n 1 --model $(MODEL) --round smoke && python3 grade.py smoke

round:                 ## full round: all runnable scenarios x N (costs model tokens; check limits first)
	python3 run.py all --n $(N) --model $(MODEL) --round $(ROUND) && python3 grade.py $(ROUND)

heldout:               ## the sealed set — run ONLY to check a skill fix generalises, never to tune rules
	python3 run.py heldout --n 1 --model $(MODEL) --round heldout-$(ROUND) && python3 grade.py heldout-$(ROUND)

grade:                 ## re-grade + re-report an existing round
	python3 grade.py $(ROUND)

drift:                 ## free drift checks over the skills checkout
	python3 drift.py

clean:
	rm -rf runs/smoke
