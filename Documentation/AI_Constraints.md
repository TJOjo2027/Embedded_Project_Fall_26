# AI Development Constraints

## Purpose

AI tools may be used to implement software, generate tests, explain code, and assist with debugging. AI must work within the project's existing architecture and design.

The engineering team is responsible for all design decisions. AI is an implementation assistant, not the system architect.

---

## Authoritative Documents

The following project artifacts take precedence over any AI-generated suggestion:

1. Requirements Specification
2. Software Design Document
3. Architecture Diagrams
4. UML Class Diagrams
5. MQTT ICD
6. AI Development Constraints

If an AI recommendation conflicts with these documents, follow the project documentation.

---

## Development Scope

AI may only create or modify code within the source directory specified by the developer and the corresponding unit test directory.

Example:

Current development scope:

```text
src/subsystems/drive_control/
```

Allowed directories:

```text
src/subsystems/drive_control/
tests/drive_control/
```

Do not create, modify, or refactor code outside the specified scope.

---

## Directory Constraints

AI shall not:

- Create new top-level directories
- Move files
- Rename files or directories
- Create new subsystems
- Modify unrelated subsystems

unless explicitly instructed.

---

## Design Constraints

Follow the Software Design Document and UML Class Diagrams exactly.

AI shall not:

- Redesign the architecture
- Change subsystem responsibilities
- Rename classes
- Change class relationships
- Add alternative implementations that conflict with the design

Implement the design. Do not redesign it.

---

## Interface Constraints

AI shall not modify:

- Class names
- Public method names
- Function signatures
- Message formats
- MQTT topics

unless explicitly instructed