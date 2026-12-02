.PHONY: data train test serve all

data:
	python -m huiscore.generate_data
	python -m huirec.generate_data

train:
	python -m huiscore.train
	python -m huirec.train

test:
	pytest -q

serve:
	uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

all: data train test
