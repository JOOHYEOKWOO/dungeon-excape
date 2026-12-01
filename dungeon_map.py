import pygame


DUNGEON_MAP = [
    "###############",
    "#S....#...K...#",
    "#.###.#.###.#.#",
    "#.#H..#...#.#G#",
    "#.#.#####.#.#.#",
    "#.#PB...#.#.#.#",
    "#.#####.#.H.#.#",
    "#.....#.....E.#",
    "###############",
]

BOSS_ROOM_MAP = [
    "#################",
    "#...............#",
    "#...............#",
    "#...............#",
    "#...............#",
    "#S..............#",
    "#...............#",
    "#...............#",
    "#...............#",
    "#...............#",
    "#################",
]

STAGE_MAPS = (
    DUNGEON_MAP,
    [
        "###################",
        "#S....#...........#",
        "#.###.#.#########.#",
        "#...#.#.......#...#",
        "#B#.#.#######.#.#.#",
        "#.#.#.....H...#.#.#",
        "#.#.#####.###.#.#.#",
        "#.#.....#...#.#...#",
        "#.#####.###.#####.#",
        "#.....P.GK#.......#",
        "#.###.#...#....E..#",
        "#...H.#..........B#",
        "#...###.##########.",
        "###################",
    ],
    [
        "####################",
        "#S....#............#",
        "#.###.#.##########.#",
        "#.#H#.#........#...#",
        "#.#.#.######.#.#.#.#",
        "#...#......#.#.#.#.#",
        "#.########.#.#...#.#",
        "#........#.#.###.#.#",
        "####.###.#.#.....#.#",
        "#..P...#.#.#####.#.#",
        "#.###K.#.#.....#.#.#",
        "#...#H..#.###G.#.#.#",
        "#B..#####...#..G..E#",
        "####################",
    ],
    BOSS_ROOM_MAP,
)

TILE_SIZE = 40
BOSS_STAGE_INDEX = 3


def get_stage_count():
    return len(STAGE_MAPS)


def get_stage_map(stage_index):
    return STAGE_MAPS[max(0, min(stage_index, get_stage_count() - 1))]


def get_map_size(stage_index=0):
    stage_map = get_stage_map(stage_index)
    return len(stage_map[0]), len(stage_map)


def get_tile_size(stage_index=0):
    return 40 if stage_index == 0 else 32


def get_tile_origin(floor_rect, stage_index=0):
    map_width, map_height = get_map_size(stage_index)
    tile_size = get_tile_size(stage_index)
    return pygame.Vector2(
        floor_rect.centerx - map_width * tile_size / 2,
        floor_rect.centery - map_height * tile_size / 2,
    )


def tile_rect(column, row, floor_rect, stage_index=0):
    origin = get_tile_origin(floor_rect, stage_index)
    tile_size = get_tile_size(stage_index)
    return pygame.Rect(
        round(origin.x + column * tile_size),
        round(origin.y + row * tile_size),
        tile_size,
        tile_size,
    )


def get_special_tiles(floor_rect, stage_index=0):
    start = exit_tile = None
    for row, line in enumerate(get_stage_map(stage_index)):
        for column, tile in enumerate(line):
            if tile == "S":
                start = tile_rect(column, row, floor_rect, stage_index)
            elif tile == "E":
                exit_tile = tile_rect(column, row, floor_rect, stage_index)
    return start, exit_tile


def get_wall_rects(floor_rect, stage_index=0):
    return [
        tile_rect(column, row, floor_rect, stage_index)
        for row, line in enumerate(get_stage_map(stage_index))
        for column, tile in enumerate(line)
        if tile == "#"
    ]


def get_object_rects(floor_rect, stage_index=0):
    objects = {}
    for row, line in enumerate(get_stage_map(stage_index)):
        for column, tile in enumerate(line):
            if tile in ("K", "H", "P", "B", "G"):
                objects.setdefault(tile, []).append(
                    tile_rect(column, row, floor_rect, stage_index)
                )
    return objects


def get_monster_spawns(floor_rect, stage_index=0):
    """Return (monster kind, tile rect) pairs for the selected stage."""
    spawns_by_stage = (
        (("goblin", 3, 1), ("orc", 10, 7)),
        (("goblin", 7, 5), ("orc", 14, 11)),
        (("goblin", 6, 5), ("orc", 6, 9)),
        (("skeleton_mage", 13, 5),),
    )
    spawns = spawns_by_stage[max(0, min(stage_index, len(spawns_by_stage) - 1))]
    return [
        (kind, tile_rect(column, row, floor_rect, stage_index))
        for kind, column, row in spawns
    ]
