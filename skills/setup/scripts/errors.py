"""Exit codes and the question of setup. A controlled stop is a `messages_base.Failure` with a catalogue code."""

EXIT_OK = 0
EXIT_STOP = 1  # precondition failed: the finished message is in the result or on stderr
EXIT_ASK = 2  # input missing: the question is in the result


class Ask(Exception):
    """An input is missing. `code` names the question for the user, `facts` fill it."""

    def __init__(self, code, **facts):
        super().__init__(code)
        self.code = code
        self.facts = facts
