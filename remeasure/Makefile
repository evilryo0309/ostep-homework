.PHONY: test graphs measure

test:
	python3 -m unittest discover -s tests

graphs: .venv
	.venv/bin/python graphs.py

# RUN names the folder in data/, for example: make measure RUN=run-3
measure:
	python3 measure.py data/$(RUN)

.venv: requirements.txt
	python3 -m venv .venv
	.venv/bin/pip install --quiet -r requirements.txt
	touch .venv
