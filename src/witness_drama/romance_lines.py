"""Story text for a growing romance. SPOILERS: contains dialogue.

{witness} is the Sim who fell for {target}.
"""
SCENES = {
    'tease': {
        'title': "{witness} teases {target}",
        'text': (
            "\"Careful, {target}. Keep smiling like that and people will talk.\"",
            "\"Were you looking for me, or is this a very lucky accident?\"",
        ),
        'accept': "Tease back", 'refuse': "Shut it down",
        'accepted': "{target} grins. \"Maybe I was looking for you.\"",
        'refused': "{target} shakes their head. \"Let's not do this.\"",
    },
    'kiss': {
        'title': "{witness} leans in",
        'text': (
            "The talking stops. {witness} steps closer and leans in to kiss "
            "{target}.",
            "Halfway through a sentence, {witness} gives up on words and "
            "leans in.",
        ),
        'accept': "Kiss back", 'refuse': "Pull away",
        'accepted': "{target} kisses {witness} back.",
        'refused': "{target} pulls away. {witness} stops at once. \"I'm sorry.\"",
    },
    'makeout': {
        'title': "{witness} and {target}",
        'text': (
            "Neither of them is pretending any more. {target} is close enough "
            "to touch.",
            "\"Tell me to leave,\" says {witness}, not moving.",
        ),
        'accept': "Pull them closer", 'refuse': "Slow down",
        'accepted': "The rest of the world can wait.",
        'refused': "\"Not today,\" says {target}, still smiling.",
    },
}
