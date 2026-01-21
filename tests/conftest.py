"""Pytest configuration and fixtures."""

import pytest
from pathlib import Path


@pytest.fixture
def sample_text():
    """Sample documentation text for testing."""
    return """
# Introduction to Rust

Rust is a systems programming language that runs blazingly fast, prevents segfaults,
and guarantees thread safety.

## Why Rust?

Rust offers several key advantages:

1. Performance comparable to C and C++
2. Memory safety without garbage collection
3. Concurrency without data races
4. Zero-cost abstractions

## Getting Started

To install Rust, visit https://www.rust-lang.org/tools/install.

### Your First Program

Create a new project with Cargo:

```
cargo new hello_world
cd hello_world
```

Then edit `main.rs`:

```rust
fn main() {
    println!("Hello, world!");
}
```

Run with `cargo run`.

## Variables and Mutability

Variables in Rust are immutable by default.

### Example

```rust
let x = 5;  // immutable
let mut y = 5;  // mutable
y = 6;  // allowed
```
"""


@pytest.fixture
def sample_chunk_metadata():
    """Sample metadata for chunks."""
    return {
        "source": "Rust Book",
        "url": "https://doc.rust-lang.org/book/",
        "framework": "rust",
        "chapter": "Chapter 1: Getting Started",
        "has_code_examples": True,
    }


@pytest.fixture
def temp_data_dir(tmp_path):
    """Temporary directory for test data."""
    data_dir = tmp_path / "data" / "processed"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir
