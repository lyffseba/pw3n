.PHONY: test plan doctor smoke

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

plan:
	PYTHONPATH=src python3 -m pwendi plan

doctor:
	PYTHONPATH=src python3 -m pwendi doctor

smoke:
	PYTHONPATH=src python3 -m pwendi.smoke
