"""Settings you can safely change. Rebuild the mod after editing."""

# Show a pop-up each time a witness is recorded (useful while testing).
SHOW_TEST_NOTIFICATIONS = True

# Write every decision to WitnessDrama.log (useful while testing).
LOG_DECISIONS = True

# Interactions with these words are logged even when they do not count.
LOG_UNKNOWN_WORDS = ('kiss', 'makeout', 'romance', 'woohoo', 'cuddle')

# How far away (in metres/tiles) a witness can be.
MAX_WITNESS_DISTANCE = 12.0

# While an intimate moment is happening, look for witnesses this often.
CHECK_EVERY_SIM_MINUTES = 1

# Stop watching one interaction after this long, as a safety limit.
MAX_WATCH_SIM_MINUTES = 180

# The same witness seeing the same couple again within this time updates
# the existing memory instead of creating a new one.
SAME_INCIDENT_SIM_HOURS = 6

# Friendship score needed before a witness counts as a "friend".
FRIEND_SCORE = 30

# --- Confrontations -----------------------------------------------------
# A witness waits a random time between these before confronting.
CONFRONT_MIN_HOURS = 4
CONFRONT_MAX_HOURS = 24

# Quiet time between two confrontations, so witnesses do not all queue up.
CONFRONT_GAP_SIM_MINUTES = 180

# Try again after this long if the Sims could not meet.
CONFRONT_RETRY_SIM_MINUTES = 60

# How long the witness may take to walk over, and how close is close enough.
CONFRONT_WALK_SIM_MINUTES = 45
CONFRONT_DISTANCE = 3.0
CONFRONT_CHECK_SIM_MINUTES = 2

# The game's own interaction used to make the witness walk over.
WALK_OVER_INTERACTION = 'sim_Chat'

# Friendship lost, multiplied by how serious the act was (1 to 4).
CONFRONT_FRIENDSHIP_LOSS = {'partner': 15, 'family': 8, 'friend': 5}

# --- Conversations ------------------------------------------------------
# How likely each answer is when the player does not choose it.
REPLY_WEIGHTS = {'amends': 20, 'confess': 25, 'excuse': 20, 'deny': 20, 'blame': 15}
DECISION_WEIGHTS = {
    'amends': {'forgive': 65, 'distance': 30, 'cut_off': 5},
    'confess': {'forgive': 50, 'distance': 40, 'cut_off': 10},
    'excuse': {'forgive': 20, 'distance': 50, 'cut_off': 30},
    'deny': {'forgive': 5, 'distance': 45, 'cut_off': 50},
    'blame': {'forgive': 2, 'distance': 28, 'cut_off': 70},
    'silent': {'forgive': 10, 'distance': 60, 'cut_off': 30},
    # Denying works better on someone who only heard about it.
    'deny_heard': {'forgive': 35, 'distance': 50, 'cut_off': 15},
}

# Friendship and romance changes, added to the loss from being confronted.
REPLY_FRIENDSHIP = {'amends': 12, 'confess': 8, 'excuse': 0, 'deny': -5, 'blame': -10,
                    'silent': 0}
DECISION_FRIENDSHIP = {'forgive': 20, 'distance': 0, 'cut_off': -20}
DECISION_ROMANCE = {'forgive': -5, 'distance': -15, 'cut_off': -40}

# --- Kinder reactions ---------------------------------------------------
# Chance in percent that a witness is not upset. The rest react badly.
# Betrayed partners are always upset, though they can still forgive.
SUPPORTIVE_CHANCE = 25
ATTRACTED_CHANCE = 25
ATTRACTION_OPPOSITE_GENDER_ONLY = True

# Answers when the player does not choose, and what each one changes.
KIND_REPLY_WEIGHTS = {
    'supportive': {'welcome': 50, 'friendly': 35, 'decline': 15},
    'attracted': {'welcome': 35, 'friendly': 40, 'decline': 25},
}
KIND_FRIENDSHIP = {
    'supportive': {'welcome': 20, 'friendly': 12, 'decline': 2},
    'attracted': {'welcome': 12, 'friendly': 10, 'decline': -5},
}
ATTRACTED_ROMANCE = {'welcome': 30, 'friendly': 8, 'decline': 0}

# --- Slow romance (after an attracted witness was not turned down) -------
ROMANCE_CHECK_SIM_MINUTES = 1
ROMANCE_MIN_HOURS = 8           # time between teasing, kiss and making out
ROMANCE_MAX_HOURS = 24

# Chance in percent that a Sim you do not control accepts. Their romance
# score is added to this, up to 90.
ROMANCE_BASE_CHANCE = {'tease': 55, 'makeout': 35}

# (friendship, romance) for each answer.
ROMANCE_CHANGES = {
    'tease': {'accept': (5, 10), 'refuse': (-5, 0)},
    'makeout': {'accept': (5, 25), 'refuse': (0, 0)},
}

# The game's own interactions, best first. If the game refuses one, the next
# is tried. The sitting one only works while both Sims cuddle on a seat.
ROMANCE_ACTIONS = {
    'tease': ('mixer_social_Flirt_targeted_romance_alwaysOn',),
    'kiss': ('mixer_social_PassionateKiss_targeted_romance_emotionSpecific',
             'mixer_social_FirstKiss_targeted_romance_STC',
             'mixer_social_Kiss_targeted_romance_middleScore'),
    # What the kissed Sim does afterwards.
    'scold': ('mixer_social_YellAT_targeted_mean',
              'mixer_social_Insult_Mean_STC'),
    'shy': ('mixer_social_ShareInsecurities_targeted_friendly_emotionSpecific',
            'mixer_social_DeepConversation_targeted_Friendly_MiddleScore'),
    'kiss_back': ('mixer_social_PassionateKiss_targeted_romance_emotionSpecific',
                  'mixer_social_Kiss_targeted_romance_middleScore'),
    # The Physical Intimacy menu, strongest first. The first one the game allows
    # is used. Move a line up to prefer it. Every line needs its comma.
    'makeout': (
        'TURBODRIVER:WickedWhims_AutoStart_AskForSex_Adaptive',  # Make a Move
        'mixer_social_SteamyMakeout_targeted_romance_middleScore',
        'mixer_social_SitIntimate_MakeOut_targeted_romance_highScore',
        'TURBODRIVER:WickedWhims_AffSocial_Romance_PassionateGroping',
        'TURBODRIVER:WickedWhims_AffSocial_Romance_LongKiss',
        'mixer_social_FrenziedKiss_targeted_romance_emotionSpecific',
        'mixer_social_PassionateKiss_targeted_romance_emotionSpecific',
        'mixer_social_DipKiss_targeted_romance_middleScore',
        'mixer_social_KissNeck_targeted_romance_middleScore',
        'mixer_social_Kiss_targeted_romance_middleScore',
    ),
}

# If the game's mood or score rules block every action above, play this one
# anyway. It must be something two standing Sims can do.
ROMANCE_FORCED = {
    'tease': 'mixer_social_Flirt_targeted_romance_alwaysOn',
    'kiss': 'mixer_social_PassionateKiss_targeted_romance_emotionSpecific',
    'makeout': None,            # never forced
    'scold': 'mixer_social_YellAT_targeted_mean',
    'shy': 'mixer_social_ShareInsecurities_targeted_friendly_emotionSpecific',
    'kiss_back': 'mixer_social_PassionateKiss_targeted_romance_emotionSpecific',
}

# What Sims act out while they talk. The first one is forced if all are blocked.
SCENE_ACTIONS = {
    'angry': ('mixer_social_YellAT_targeted_mean',
              'mixer_social_ChewOut_targeted_mean_emotionSpecific'),
    'slap': ('mixer_social_SlapEmSilly_targeted_mischief_skills',),
    'cold': ('mixer_social_BrushOff_targeted_mean_emotionSpecific',
             'mixer_social_DismissGoodness_targeted_mean_alwaysOn'),
    'sorry': ('mixer_social_Apologize_targeted_friendly_lowScore',
              'mixer_social_BegForgiveness_targeted_friendly_lowScore'),
    'talk': ('mixer_social_DeepConversation_targeted_Friendly_MiddleScore',),
    'support': ('mixer_social_Hug_Friendly_Middlescore_NoMoodTest',
                'mixer_social_CheerUp_targeted_friendly_emotionSpecific'),
}
REPLY_ANIMATION = {'amends': 'sorry', 'confess': 'sorry', 'excuse': 'talk',
                   'deny': 'cold', 'blame': 'angry', 'silent': None}
DECISION_ANIMATION = {
    'forgive': 'support', 'distance': 'cold', 'cut_off': 'angry'}
KIND_ANIMATION = {              # the witness first, then the answer
    'supportive': {'opening': 'support', 'welcome': 'support',
                   'friendly': 'talk', 'decline': 'cold'},
    'attracted': {'opening': 'tease', 'welcome': 'tease',
                  'friendly': 'talk', 'decline': 'cold'},
}
SCENE_PART_SIM_MINUTES = 15     # stop waiting for one animation after this
SCENE_REPLAYS = 3               # times to replay an interrupted animation
CHAT_RESTARTS = 3               # times to reopen a chat the game closed early
SCENE_MAX_SIM_MINUTES = 120     # the whole talk, including your answer

# If their friendship or romance (-100 to 100) is this low they hate each other,
# and the surprise kiss becomes a slap. The slap ends the story.
HATE_SCORE = -30
SLAP_CHANGES = (-15, -10)       # (friendship, romance)

# How the other Sim takes the surprise kiss. Their romance score (0 to 100) is
# added to kiss_back and taken away from scold.
KISS_REACTIONS = {'scold': 35, 'shy': 30, 'kiss_back': 35}
KISS_CHANGES = {                # (friendship, romance)
    'scold': (-12, -15), 'shy': (3, 10), 'kiss_back': (5, 25)}

# --- Gossip -------------------------------------------------------------
GOSSIP_CHECK_SIM_MINUTES = 5
GOSSIP_FIRST_HOURS = 6          # quiet time after the sighting
GOSSIP_GAP_HOURS = 8            # time between tellings of the same story
GOSSIP_MAX_TOLD = 5             # Sims who can be told each story

# Chance in percent, by what the witness decided in the confrontation.
GOSSIP_CHANCE = {'forgive': 15, 'distance': 45, 'cut_off': 85,
                 'supportive': 5, 'attracted': 15}
GOSSIP_CHANCE_DEFAULT = 50
GOSSIP_BELIEVE_CHANCE = {'betrayed': 70, 'other': 75}
GOSSIP_DOUBT_LOSS = 8           # friendship lost when not believed
GOSSIP_OPINION_LOSS = 3         # times how serious the act was (1 to 4)

# --- What counts as intimate -------------------------------------------
# These are pieces of the game's own interaction names, in lower case.

# Real woohoo interactions the game does not always tag as woohoo.
WOOHOO_WORDS = ('bed_woohoo',)

# 'passionategroping' and 'longkiss' are WickedWhims romance actions.
MAKE_OUT_WORDS = ('makeout', 'passionategroping')

KISS_WORDS = (
    'longkiss', 'firstkiss', 'dipkiss', 'passionatekiss', 'frenziedkiss', 'suavekiss',
    'flutterkiss', 'kissneck', 'kissandmakeup', 'intimate_kiss',
    'mixer_social_kiss_targeted_romance', 'paireddancing_userdirected_kiss',
)

CUDDLE_WORDS = ('sitintimate_cuddle_targeted_looping', 'cuddleonbed_cuddle')

# Casual affection, conversations and menus. These never count.
IGNORE_WORDS = (
    'cheek', 'kisshand', 'blowakiss', 'blowkiss', 'airkiss', 'greeting',
    'family', 'pets_', 'baby_', 'poison', 'wanttomakeout', 'askto', 'picker',
    'chooser', 'recap', 'listen', '_teen', 'wedding',
)

# Places a bystander cannot see into. Nothing is recorded for these.
HIDDEN_PLACE_WORDS = (
    'closet', 'tent_', 'rocket', 'coffin', 'crypt', 'telescope',
    'observatory', 'treehouse', 'lighthouse', 'dumpster', 'outhouse',
    'photobooth', 'walkinsafe', 'leafpile', 'bush', 'sleepingpod', 'cave',
    'steamroom', 'secretpassage', 'hauntedhouse', 'tunnellove', 'motel',
)
