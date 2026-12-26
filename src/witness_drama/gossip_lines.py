"""Story text for gossip. SPOILERS: contains dialogue.

{teller}, {listener}, {a} and {b} (the couple) are replaced with first names.
"""
TELL = {
    'betrayed': (
        "There's no easy way to say this, {listener}. It's about {a} and {b}.",
        "You should hear this from someone who cares about you. {a} and {b}...",
    ),
    'other': (
        "You didn't hear this from me, but {a} and {b} are more than friends.",
        "I can't keep this to myself any longer. {a} and {b}. Together.",
    ),
}
BELIEVED = {
    'betrayed': "I think part of me already knew.",
    'other': "Now that you say it, it makes sense.",
}
DOUBTED = {
    'betrayed': "No. Why would you say something like that to me?",
    'other': "That doesn't sound like them. Be careful what you repeat.",
}
ASK_TITLE = "{teller} knows a secret"
ASK_TEXT = "{listener} is right here. Should {teller} tell them about {a} and {b}?"
ASK_YES = "Tell {listener}"
ASK_NO = "Keep it secret"
