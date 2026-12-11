class EconomyConfig:
    DAILY_REWARD = 1000
    
    STARTING_BALANCE = 0
    
    ROLE_CREATION_COST = 20000
    
    ROLE_EXTEND_COST = 15000
    
    ROLE_COLOR_CHANGE_COST = 5000
    
    ROLE_NAME_CHANGE_COST = 5000
    
    ROLE_DURATION_DAYS = 30

class GamesConfig:
    MIN_BET = 1
    
    MAX_BET = 10000
    
    FLIP_WIN_MULTIPLIER = 1.0
    
    KND_WIN_MULTIPLIER = 1.0

class RolesConfig:
    MAX_ROLE_NAME_LENGTH = 100
    
    MIN_ROLE_NAME_LENGTH = 2
    
    FORBIDDEN_ROLE_NAMES = ['admin', 'moderator', 'модератор', 'админ', 'everyone', 'все']
