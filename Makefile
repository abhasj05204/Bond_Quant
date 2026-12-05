PYTHON ?= python
export PYTHONPATH := src

.PHONY: run test docker
run:
	$(PYTHON) -m bondquant smoke --input data/samples/engine.json

test:
	$(PYTHON) -m unittest discover -s tests -v

docker:
	docker build -t bondquant:local .
	docker run --rm bondquant:local
