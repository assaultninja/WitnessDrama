"""Story text for the conversations. SPOILERS: contains dialogue.

{witness}, {target} and {other} are replaced with first names.
"""
# What the confronted Sim can say: button text, by who is confronting them.
REPLIES = {
    'amends': {
        'partner': "I love you. It's over with {other}, and I'll earn you back.",
        'family': "You mean a lot to me. I'm ending it, and I'll make it right.",
        'friend': "I'm lucky to have you. I'm ending it today.",
    },
    'confess': {
        'partner': "It's true. I'm so sorry. You can ask me anything.",
        'family': "It's true. I'm glad I can finally talk to you.",
        'friend': "It's true. Thank you for coming to me first.",
    },
    'excuse': {
        'partner': "I felt alone, and {other} was there.",
        'family': "Things at home are more complicated than they look.",
        'friend': "It just happened. I never planned it.",
    },
    'deny': {
        'partner': "You're imagining things. {other} is a friend.",
        'family': "You misunderstood what you saw.",
        'friend': "That wasn't what it looked like.",
    },
    'blame': {
        'partner': "Maybe ask yourself why I went looking.",
        'family': "This is none of your business.",
        'friend': "Were you spying on me?",
    },
}
SILENT = "{target} says nothing."

# What the witness decides: button text, also used as the closing line.
DECISIONS = {
    'forgive': {
        'partner': "I'm still hurt. But I want us to try again.",
        'family': "I'm on your side. Just make this right.",
        'friend': "All right. I'm still your friend.",
    },
    'distance': {
        'partner': "I need time. Don't ask me how much.",
        'family': "I can't talk to you about this today.",
        'friend': "I need some space from all this.",
    },
    'cut_off': {
        'partner': "I don't know who you are any more.",
        'family': "Don't expect me to cover for you.",
        'friend': "Then we have nothing left to say.",
    },
}
