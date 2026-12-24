# 2. Python with FastAPI for the backend

- **Status:** accepted, 2026-12-19
- **Plan reference:** D2

## Context

Learning AI implementation is the main goal of the project, followed by backend, data and production practices. The backend will hold an agent, evals, embeddings and a ranking algorithm.

## Decision

Python 3.14 with FastAPI, SQLAlchemy 2.1, Alembic and Pydantic. Types are checked with mypy, code is linted with Ruff, and dependencies are managed by uv.

## Options considered

- **NestJS.** One language across the repo, but a thinner ecosystem for evals and data work.
- **Spring Boot.** Strong enterprise patterns, and Spring AI 2.x is stable. It has fewer AI examples and the most setup.

## Consequences

- The best-supported AI tools are available directly.
- The repo has two languages, two package managers and two sets of checks.
- Python does not enforce types when the code runs. Strict type checking in CI and Pydantic validation at the edges make up for that.
- We stay on Python 3.14 until the AI packages support 3.15.

## Revisit when

The goal shifts to Java-heavy backend roles. Rebuilding the `ranking` module in Spring Boot would then be a contained exercise.
