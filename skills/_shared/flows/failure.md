# Failures and stops

Every skill with scripts follows this.

- A failure or stop that a script of this plugin reports carries the finished message: the field `message` of its result, otherwise stderr. Write it unchanged: do not translate, shorten, extend or comment it into something else. `code`, `detail` and the other fields are a diagnosis, shown only when the person asks.
- When no script reported it (a call ends without a message, a script or needed file is missing, a tool is missing, the host refuses a call), get the text with the call of the skill and write it unchanged:
  `_shared/scripts/messages_base.py --skill <name of the skill> --message-language <operator language>`.
  Never word such a message yourself.
- Do not run a repair command, retry silently or guess a cause. A question (exit `2`) is not a failure.
