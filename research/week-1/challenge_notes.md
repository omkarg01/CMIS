# Challenge Notes
## Week 1 - Component 1: Memory Model & Representation

---

# Challenge 1

## Question

Why not rely entirely on the LLM's context window instead of building an external memory system?

### Discussion

Large context windows increase cost and latency while still lacking persistent memory across conversations.

### Outcome

External memory remains necessary.

Decision unchanged.

---

# Challenge 2

## Question

Why not store the entire conversation instead of creating structured memories?

### Discussion

Raw conversations contain redundant, temporary, and low-value information.

Efficient retrieval requires structured representations.

### Outcome

Structured memories are preferred.

Decision unchanged.

---

# Challenge 3

## Question

Why introduce explicit Read and Write interfaces instead of exposing database operations directly?

### Discussion

Dedicated interfaces separate business logic from storage implementation.

This improves maintainability and testing.

### Outcome

Adopt explicit interfaces.

---

# Challenge 4

## Question

Why use scoring-based retrieval instead of keyword search?

### Discussion

Keyword matching cannot reliably retrieve semantically related memories.

Scoring enables flexible ranking using multiple signals.

### Outcome

Prototype attention-inspired retrieval.

---

# Challenge 5

## Question

Why support mutable memory instead of append-only storage?

### Discussion

Users change preferences, locations, and goals over time.

Without updates, conflicting memories accumulate.

### Outcome

Support update operations.

---

# Challenge 6

## Question

Why reject Neural Turing Machine style differentiable memory?

### Discussion

The paper solves a different problem: trainable neural memory.

Genesis focuses on production software architecture with explicit control, observability, and maintainability.

### Outcome

Reject differentiable memory implementation while retaining architectural principles.

---

# Key Lessons

- External memory should be treated as a software subsystem rather than a database.
- Memory interaction should occur through explicit interfaces.
- Retrieval quality is more important than retrieval quantity.
- Memory updates require dedicated lifecycle management.
- Research papers provide architectural principles, not production-ready implementations.

---

# Decisions Changed During Review

None.

The review reinforced the current architectural direction while identifying retrieval scoring and mutable memory as the highest-priority additions.
