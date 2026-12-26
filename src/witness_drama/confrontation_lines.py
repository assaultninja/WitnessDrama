"""Story text for confrontations. SPOILERS: contains dialogue.

{witness}, {target} and {other} are replaced with first names.
"""
# Used when the Sim was told about it instead of seeing it.
HEARD_LINES = {
    'partner': (
        "Someone told me about you and {other}. I want to hear it from you.",
        "Tell me it isn't true, {target}. You and {other}.",
    ),
    'family': (
        "People are talking about you and {other}. What is going on?",
    ),
    'friend': (
        "I heard something about you and {other}. Is it true?",
    ),
}

LINES = {
    'partner': (
        "I saw you with {other}. I have been trying to find a reason that "
        "doesn't hurt. I can't.",
        "Don't say it was nothing, {target}. I was standing right there.",
        "How long were you going to let me believe in us?",
    ),
    'family': (
        "I saw you with {other}, {target}. Someone at home trusts you.",
        "I have kept quiet since that day. I can't look at you and pretend.",
        "This isn't the {target} I know. What were you thinking?",
    ),
    'friend': (
        "I'm your friend, so I'm saying it to your face: I saw you and {other}.",
        "You put me in a terrible position, {target}. I know about {other}.",
        "Tell them the truth before somebody else does.",
    ),
}
