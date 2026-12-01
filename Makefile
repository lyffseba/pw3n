.PHONY: test plan doctor

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

plan:
	PYTHONPATH=src python3 -m pwendi plan

doctor:
	PYTHONPATH=src python3 -m pwendi doctor
