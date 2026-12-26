"""Story text for kinder reactions. SPOILERS: contains dialogue.

{witness}, {target} and {other} are replaced with first names.
"""
OPENINGS = {
    'supportive': (
        "I saw you with {other}. I'm not here to judge. Are you happy?",
        "I know about {other}. Whatever you decide, you can talk to me.",
        "You smiled at {other} like you haven't smiled in years, {target}.",
    ),
    'attracted': (
        "I saw you with {other}. I keep wishing it had been me.",
        "I should be shocked, {target}. Instead I can't stop thinking of you.",
        "Ever since I saw you with {other}, I notice when you enter a room.",
    ),
}
REPLIES = {
    'supportive': {
        'welcome': "You don't know how much I needed to hear that.",
        'friendly': "Thank you. Let's keep this between us.",
        'decline': "I'd rather not talk about it.",
    },
    'attracted': {
        'welcome': "Then stop wishing, and stay a while.",
        'friendly': "I'm flattered. Let's just be friends for now.",
        'decline': "I don't feel that way. I'm sorry.",
    },
}
