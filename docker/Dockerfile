# Custom JupyterLab image: starts from the official scipy-notebook (ARM64-ready)
# and bakes in the Postgres driver + SQLAlchemy + python-dotenv, so a fresh
# container already has everything a notebook needs to reach the database —
# no `pip install` at runtime that would vanish when the container is recreated.
FROM quay.io/jupyter/scipy-notebook:latest

RUN pip install --no-cache-dir psycopg2-binary sqlalchemy python-dotenv
