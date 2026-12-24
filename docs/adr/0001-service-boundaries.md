# 1. Separate web app and one modular API

- **Status:** accepted, 2026-12-19
- **Plan reference:** D1

## Context

The product starts as a web app and may gain a mobile app. It needs normal request handling, slow background work (photo processing, AI labeling) and a streaming AI assistant. One person is building it.

## Decision

Two deployable apps: a Next.js web app and one FastAPI service. The API is a modular monolith with the modules `accounts`, `catalog`, `media`, `ranking` and `assistant`. A background worker runs from the same codebase as a separate process.

## Options considered

- **One Next.js full-stack app.** Least setup, but a mobile app would depend on the web app, and AI code would have to be TypeScript.
- **Microservices.** Independent scaling, at the price of network failures and distributed data. No current need justifies that.

## Consequences

- Web and mobile use the same API and the same access rules.
- The web app and API can drift apart. The API publishes an OpenAPI file, the TypeScript client is generated from it, and CI fails if the two disagree.
- There are two things to deploy and monitor.
- Modules call each other's service functions and never each other's tables. This is a rule we have to enforce, because the language will not.

## Revisit when

One module needs to scale or deploy on a different schedule from the rest.
