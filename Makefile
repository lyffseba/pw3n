.PHONY: test plan doctor smoke

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

plan:
	PYTHONPATH=src python3 -m pw3n plan

doctor:
	PYTHONPATH=src python3 -m pw3n doctor

smoke:
	PYTHONPATH=src python3 -m pw3n.smoke
