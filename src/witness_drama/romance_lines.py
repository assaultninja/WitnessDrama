"""Story text for a growing romance. SPOILERS: contains dialogue.

{witness} is the Sim who fell for {target}.
"""
# {other} is the Sim that {target} was caught with.
SLAP = {
    'title': "{witness} slaps {target}",
    'text': (
        "{witness}: \"You are having an affair with {other}! How dare you!\"",
        "{witness}: \"I saw you with {other}. How dare you look me in the "
        "eye!\"",
        "{witness}: \"You and {other}, behind everyone's back? How dare you, "
        "{target}!\"",
        "{witness}: \"That is for sneaking around with {other}!\"",
    ),
    'after': (
        "{target}: \"Are you out of your mind? Don't you ever touch me "
        "again!\"",
        "{target}: \"What happens between me and {other} is none of your "
        "business!\"",
        "{target}: \"You had no right to spy on me and {other}!\"",
    ),
}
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
            "The talking stops. Without a word, {witness} kisses {target}.",
            "Halfway through a sentence, {witness} gives up on words and "
            "kisses {target}.",
        ),
        'scold': "{target} steps back. \"What were you thinking? Don't ever "
                 "do that again!\" {witness} looks away. \"I'm sorry.\"",
        'shy': "{target} looks at the floor, blushing. \"I... didn't expect "
               "that.\"",
        'kiss_back': "{target} doesn't say a word, and kisses {witness} back.",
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
