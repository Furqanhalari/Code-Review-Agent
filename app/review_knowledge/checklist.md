# Code Review Checklist

## General
- Does the change match the stated purpose?
- Are edge cases handled (empty input, null values, off-by-one errors)?
- Is error handling explicit instead of silently swallowed?
- Are variable and function names clear?

## Bugs
- Check for logic errors in conditionals and loops.
- Verify boundary conditions (zero, one, max values).
- Look for race conditions or shared mutable state.
- Ensure return values are correct for all code paths.

## Error Handling
- Avoid bare `except:` or catching overly broad exceptions.
- Return or log meaningful error messages.
- Validate external input before use.
- Fail fast when required dependencies are missing.

## Readability
- Prefer small, focused functions.
- Avoid deeply nested logic — early returns help.
- Remove dead code and commented-out blocks.
- Keep consistent formatting with the rest of the file.

## Maintainability
- Avoid duplicating logic — extract shared helpers when appropriate.
- Minimize coupling between modules.
- Document non-obvious business rules with brief comments.
- Prefer explicit types or docstrings for public APIs.
