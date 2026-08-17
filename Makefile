.PHONY: install generate build test dashboard all quick

install:
	python -m pip install -r requirements.txt

generate:
	python src/generate_data.py --skus 30000 --days 14 --orders-per-day 35000

quick:
	python src/generate_data.py --skus 5000 --days 5 --orders-per-day 5000
	python src/build_warehouse.py

build:
	python src/build_warehouse.py

test:
	pytest -q

dashboard:
	streamlit run app/dashboard.py

all: generate build test
