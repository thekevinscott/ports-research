# 2026-12-16 12:16 UTC — AST operator distinctions

Kevin requested equivalent surface forms score 1 and meaningful edits such as < versus <= score below 1. The legacy tree-sitter abstraction lost operators because they are unnamed children. A new regression reproduced zero distance for < versus <=; retaining operator spellings in node labels makes all eight Python/TypeScript regression cases pass. Existing node counts stay unchanged.

Unit suite: 179 passed. The separate combined Python pilot already preserved operators; its existing real-pair numbers are unchanged. No gbnf source was edited.
