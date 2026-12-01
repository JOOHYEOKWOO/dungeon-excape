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
)

TILE_SIZE = 40


def get_stage_count():
    return len(STAGE_MAPS)


def get_stage_map(stage_index):
    return STAGE_MAPS[max(0, min(stage_index, get_stage_count() - 1))]


def get_map_size(stage_index=0):
    stage_map = get_stage_map(stage_index)
    width = len(stage_map[0])
    height = len(stage_map)
    return width, height


def get_tile_size(stage_index=0):
    return 40 if stage_index == 0 else 32


def get_tile_origin(floor_rect, stage_index=0):
    map_width, map_height = get_map_size(stage_index)
    tile_size = get_tile_size(stage_index)
    map_pixel_width = map_width * tile_size
    map_pixel_height = map_height * tile_size
    return pygame.Vector2(
        floor_rect.centerx - map_pixel_width / 2,
        floor_rect.centery - map_pixel_height / 2,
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
    stage_map = get_stage_map(stage_index)
    for row, line in enumerate(stage_map):
        for column, tile in enumerate(line):
            if tile == "S":
                start = tile_rect(column, row, floor_rect, stage_index)
            elif tile == "E":
                exit_tile = tile_rect(column, row, floor_rect, stage_index)
    return start, exit_tile


def get_wall_rects(floor_rect, stage_index=0):
    walls = []
    stage_map = get_stage_map(stage_index)
    for row, line in enumerate(stage_map):
        for column, tile in enumerate(line):
            if tile == "#":
                walls.append(tile_rect(column, row, floor_rect, stage_index))
    return walls


def get_object_rects(floor_rect, stage_index=0):
    objects = {}
    stage_map = get_stage_map(stage_index)
    for row, line in enumerate(stage_map):
        for column, tile in enumerate(line):
            if tile in ("K", "H", "P", "B", "G"):
                objects.setdefault(tile, []).append(
                    tile_rect(column, row, floor_rect, stage_index)
                )
    return objects
