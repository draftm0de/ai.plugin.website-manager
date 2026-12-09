"""Exit codes and the question of a script. A controlled stop is a `messages_base.Failure` with a catalogue code
(website_messages.py); `Ask` carries the code of a question and the choices."""

EXIT_OK = 0
EXIT_STOP = 1  # precondition failed: the finished message goes to stderr
EXIT_ASK = 2  # input missing or ambiguous: ask the user


class Ask(Exception):
    """Input is missing or ambiguous. `code` names the question, `facts` fill it, `options` are the choices."""

    def __init__(self, code, options=None, **facts):
        super().__init__(code)
        self.code = code
        self.options = options or []
        self.facts = facts
