# Contributing

Discuss a change to a contract, a definition or a public lemma before
changing it. Even a new precondition can break an existing caller.

1. Follow [setup](README.md#install). Run `tools/check-all.sh` from the checkout.
   See [verification](docs/verification.md) for individual steps and logs.
2. Keep the library total and free of effects. Prove every target without
   added axioms or holes. Keep a caller for each public guarantee.
3. Add a case in [the tests](src/tests.rt) or [the independent model](tests/differential/run.py).
   For a new mutation, add a patch and the expected diagnostic under
   [tests/refused](tests/refused).
4. Keep the README, [API](docs/api.md) and [guarantees](docs/guarantees.md)
   in step with the code. Record a removed or weaker promise in the changelog.
5. Make small commits with one-line messages. Use plain ASCII for prose.
