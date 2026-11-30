BASE_ATTRIBUTES = {
    "STR": 10,
    "INT": 10,
    "POL": 10,
    "CHA": 10,
    "LEAD": 10,
    "WIS": 10,
    "LUCK": 10,
}

BACKGROUNDS = {
    "binh_dan": {
        "name": "Bình dân",
        "bonuses": {"STR": 2, "WIS": 1},
        "gold": 10,
        "skill": "survival",
    },
    "thu_sinh": {
        "name": "Thư sinh",
        "bonuses": {"INT": 2, "POL": 1},
        "gold": 20,
        "skill": "literature",
    },
    "quan_nhan": {
        "name": "Quân nhân",
        "bonuses": {"STR": 2, "LEAD": 1},
        "gold": 15,
        "skill": "martial",
    },
    "thuong_nhan": {
        "name": "Thương nhân",
        "bonuses": {"CHA": 2, "INT": 1},
        "gold": 50,
        "skill": "trade",
    },
    "gia_dinh_sa_sut": {
        "name": "Gia đình sa sút",
        "bonuses": {"POL": 2, "CHA": 1},
        "gold": 5,
        "skill": "social",
    },
}