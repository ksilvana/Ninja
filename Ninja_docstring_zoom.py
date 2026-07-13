
# Setup Python ----------------------------------------------- #
# What: Pulls in pygame plus the stdlib helpers used here and there
# (random for particle/behavior variance, os for the tile-folder listing,
# deepcopy for cloning font-spacing dicts) and entities.py, which supplies
# the shared entity/PhysicsObject/animation classes used by the ninja,
# particles, and sprite animations. `time`, `webbrowser`, and `datetime`
# are imported but not currently used elsewhere in this file.
import pygame, sys, random, time, webbrowser, os, entities
from datetime import datetime
from copy import deepcopy
# Setup pygame/window ---------------------------------------- #
# What: Boots pygame's mixer/display and opens the real game window.
# How: The mixer is pre-initialized before pygame.init() (required for
# low-latency audio), 32 sound channels are reserved for overlapping
# SFX/voice lines, and the real window is WINDOWWIDTH x WINDOWHEIGHT. All
# drawing actually happens on the small 300x200 `Display` surface below,
# which is scaled up to fill this window once per frame at the end of the
# main loop, giving the game its low-res pixel-art look.
mainClock = pygame.time.Clock()
from pygame.locals import *
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
pygame.mixer.set_num_channels(32)
pygame.display.set_caption('Ninja')
WINDOWWIDTH = 1280
WINDOWHEIGHT = 720
screen = pygame.display.set_mode((WINDOWWIDTH, WINDOWHEIGHT),0,32)
Display = pygame.Surface((300,200))


    
def load_img(path):
    """
    What: Loads a sprite image from disk with white treated as transparent.

    How: Loads the file via pygame.image.load().convert() (fast blitting
    format) and sets a colorkey of pure white (255,255,255) so that any
    white pixels in the source PNG become transparent when drawn.
    """
    img = pygame.image.load(path).convert()
    img.set_colorkey((255,255,255))
    return img

# Colors ----------------------------------------------------- #
SKY = (134,219,251)
# Images ----------------------------------------------------- #
# What: Loads every sprite/animation/icon the game draws: the tile-set
# database, the ninja's run/wall/eat/jump/stand frames, particle-effect
# animations (jump, wall-jump, turn-around dust), bomb/lollipop/textbox
# art, ability-cooldown icons, parallax clouds, and NPC face expressions.
# How: `tile_database` is built by walking data/images/tiles/ and keying
# each file's loaded surface by its filename. Everything else is loaded
# individually via load_img() (single static sprite) or
# entities.animation() (a numbered frame sequence played back on a
# clock), all with white treated as the transparent color.
tile_list = os.listdir('data/images/tiles')
tile_database = {}
for tile in tile_list:
    if tile != 'Thumbs.db':
        img = pygame.image.load('data/images/tiles/' + tile).convert()
        img.set_colorkey((255,255,255))
        tile_database[tile] = img.copy()

ninja_run = entities.animation([[0,2],[1,2],[2,2],[3,2],[4,2],[5,2],[6,2]],'data/images/ninja/run/',['loop'])
ninja_run_key = ninja_run.start(0,0)
ninja_wall = load_img('data/images/ninja/wall_stick.png')
ninja_eat = load_img('data/images/ninja/eat.png')
ninja_jump = load_img('data/images/ninja/jump.png')
ninja_stand = load_img('data/images/ninja/standing.png')
bomb_img = load_img('data/images/bomb.png')
lollipop_img = load_img('data/images/lollipop_win.png')
textbox_img = load_img('data/images/text_box.png')
textbox_img_2 = load_img('data/images/text_box_2.png')
textbox_img.set_alpha(200)
invisibility_icon = load_img('data/images/invisibility_icon.png')
bomb_icon = load_img('data/images/bomb_icon.png')
jump_animation = entities.animation([[0,2],[1,1],[2,2],[3,1],[4,2],[5,1],[6,2],[7,1],[8,2],[9,1]],'data/images/animations/jump/',[])
wall_jump_animation = entities.animation([[0,2],[1,1],[2,2],[3,1],[4,2],[5,1],[6,2],[7,1],[8,2],[9,1]],'data/images/animations/wall_jump/',[])
turn_animation = entities.animation([[0,2],[1,2],[2,2],[3,2],[4,2],[5,2],[6,2],[7,2],[8,2]],'data/images/animations/turn/',[])
cloud_0_img = load_img('data/images/cloud_0.png')
cloud_1_img = load_img('data/images/cloud_1.png')
cloud_2_img = load_img('data/images/cloud_2.png')
cloud_3_img = load_img('data/images/cloud_3.png')
cloud_index = {'cloud_0':cloud_0_img, 'cloud_1':cloud_1_img, 'cloud_2':cloud_2_img, 'cloud_3':cloud_3_img}
ready_img = load_img('data/images/icon_ready.png')

expression_index = {'shock':None, 'confusion':None,'twitter':None,'twitter_2':None}
for expression in expression_index:
    expression_index[expression] = load_img('data/images/expressions/' + expression + '.png')
# Text ------------------------------------------------------- #
# What: A lightweight bitmap font/text renderer, used for the level
# intro dialogue, win/lose banners, and (formerly) controller-setup
# prompts, since pygame's built-in font rendering isn't used here.
# How: GenerateFont() recolors a single fixed-width glyph spritesheet
# into a per-character image lookup table; ShowText() (below) walks a
# string against that table to blit it out letter by letter, wrapping at
# WidthLimit.
def GenerateFont(FontImage,FontSpacingMain,TileSize,TileSizeY,color):
    """
    What: Builds a colored bitmap font lookup table from a single
    fixed-width character-strip spritesheet image.

    How: Takes FontSpacingMain, a dict mapping each supported character to
    its rendered pixel width (e.g. {'A': [3], ...]), and appends the
    actual per-character image surface to each entry. To recolor the
    (presumably white/black) source sheet, it loads the sheet, paints a
    solid-color surface with the requested `color`, blits the (colorkeyed
    on black) font sheet on top so the glyph shapes take on that color,
    then re-applies a white colorkey for transparency. It then walks
    FontOrder (the fixed character sequence the sheet was drawn in),
    clips out each TileSize x TileSizeY cell in turn via set_clip/
    subsurface, and appends that cropped glyph image onto the matching
    character's list entry (so each entry becomes [width, image]).
    Finally it stores TileSizeY under the 'Height' key for line-wrapping
    use in ShowText, and returns the completed FontSpacing dict.
    """
    FontSpacing = deepcopy(FontSpacingMain)
    FontOrder = ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V','W','X','Y','Z','a','b','c','d','e','f','g','h','i','j','k','l','m','n','o','p','q','r','s','t','u','v','w','x','y','z','.','-',',',':','+','\'','!','?','0','1','2','3','4','5','6','7','8','9','(',')','/','_','=','\\','[',']','*','"']
    FontImage = pygame.image.load(FontImage).convert()
    NewSurf = pygame.Surface((FontImage.get_width(),FontImage.get_height())).convert()
    NewSurf.fill(color)
    FontImage.set_colorkey((0,0,0))
    NewSurf.blit(FontImage,(0,0))
    FontImage = NewSurf.copy()
    FontImage.set_colorkey((255,255,255))
    num = 0
    for char in FontOrder:
        FontImage.set_clip(pygame.Rect(((TileSize+1)*num),0,TileSize,TileSizeY))
        CharacterImage = FontImage.subsurface(FontImage.get_clip())
        FontSpacing[char].append(CharacterImage)
        num += 1
    FontSpacing['Height'] = TileSizeY
    return FontSpacing
def ShowText(Text,X,Y,Spacing,WidthLimit,Font,surface,overflow='normal'):
    """
    What: Draws a string onto `surface` using a bitmap Font (as produced
    by GenerateFont), wrapping text to stay within WidthLimit, starting at
    (X, Y) with `Spacing` pixels between characters.

    How: Two wrapping strategies are supported via `overflow`:
      - 'normal': Text is buffered word-by-word (CurrentWord). When a
        space/newline is hit, the buffered word's total pixel width is
        measured against the remaining line width; if it wouldn't fit, the
        cursor wraps to a new line *before* drawing the word, so words are
        never split mid-word. The word's characters are then blitted one
        at a time, advancing X by each character's width plus spacing.
      - 'cut all': Characters are blitted immediately one at a time with
        no whole-word lookahead, so a word may be split across lines the
        moment the width limit or a literal newline is hit.
    Unknown characters not present in the Font dict are silently skipped
    (via the KeyError except clause). Returns the final (X, Y) cursor
    position after the text has been drawn, which callers can use to know
    where drawing left off.
    """
    Text += ' '
    OriginalX = X
    OriginalY = Y
    CurrentWord = ''
    if overflow == 'normal':
        for char in Text:
            if char not in [' ','\n']:
                try:
                    Image = Font[str(char)][1]
                    CurrentWord += str(char)
                except KeyError:
                    pass
            else:
                WordTotal = 0
                for char2 in CurrentWord:
                    WordTotal += Font[char2][0]
                    WordTotal += Spacing
                if WordTotal+X-OriginalX > WidthLimit:
                    X = OriginalX
                    Y += Font['Height']
                for char2 in CurrentWord:
                    Image = Font[str(char2)][1]
                    surface.blit(Image,(X,Y))
                    X += Font[char2][0]
                    X += Spacing
                if char == ' ':
                    X += Font['A'][0]
                    X += Spacing
                else:
                    X = OriginalX
                    Y += Font['Height']
                CurrentWord = ''
            if X-OriginalX > WidthLimit:
                X = OriginalX
                Y += Font['Height']
        return X,Y
    if overflow == 'cut all':
        for char in Text:
            if char not in [' ','\n']:
                try:
                    Image = Font[str(char)][1]
                    surface.blit(Image,(X,Y))
                    X += Font[str(char)][0]
                    X += Spacing
                except KeyError:
                    pass
            else:
                if char == ' ':
                    X += Font['A'][0]
                    X += Spacing
                if char == '\n':
                    X = OriginalX
                    Y += Font['Height']
                CurrentWord = ''
            if X-OriginalX > WidthLimit:
                X = OriginalX
                Y += Font['Height']
        return X,Y

global Font_0
Font_0 = {'A':[3],'B':[3],'C':[3],'D':[3],'E':[3],'F':[3],'G':[3],'H':[3],'I':[3],'J':[3],'K':[3],'L':[3],'M':[5],'N':[3],'O':[3],'P':[3],'Q':[3],'R':[3],'S':[3],'T':[3],'U':[3],'V':[3],'W':[5],'X':[3],'Y':[3],'Z':[3],
          'a':[3],'b':[3],'c':[3],'d':[3],'e':[3],'f':[3],'g':[3],'h':[3],'i':[1],'j':[2],'k':[3],'l':[3],'m':[5],'n':[3],'o':[3],'p':[3],'q':[3],'r':[2],'s':[3],'t':[3],'u':[3],'v':[3],'w':[5],'x':[3],'y':[3],'z':[3],
          '.':[1],'-':[3],',':[2],':':[1],'+':[3],'\'':[1],'!':[1],'?':[3],
          '0':[3],'1':[3],'2':[3],'3':[3],'4':[3],'5':[3],'6':[3],'7':[3],'8':[3],'9':[3],
          '(':[2],')':[2],'/':[3],'_':[5],'=':[3],'\\':[3],'[':[2],']':[2],'*':[3],'"':[3]}
Font_0 = GenerateFont('data/fonts/small_font.png',Font_0.copy(),5,8,(218,219,224))
# Functions -------------------------------------------------- #
# What: General-purpose helpers used by the rest of the file: small
# numeric easing/clamping utilities (normalize/cap/maximum/minimum),
# string-to-list parsing for map files (Text2List), tile-map loading and
# lookup (load_map, nearby_tiles), NPC/ninja line-of-sight raycasting
# against the tile grid (line_collide), and background cloud generation
# (gen_clouds). `collision_types` and `decor_list` classify which tile
# names in a map file count as solid ground vs. non-solid decoration.
# How: See each function's own docstring below for its specific
# behavior; load_map() in particular parses the semicolon/plus/equals-
# delimited level text files into a dict of tile-position -> tile data
# plus separate lists for spawned items, decor, and level bounds.
global collision_types
collision_types = ['grass','dirt','grass_right','grass_left','grass_top','dirt_left','dirt_right','dirt_middle','dirt_bottom','dirt_bottom_left','dirt_bottom_right','dirt_bottom_middle',
                   'brick','brick_bottom','brick_bottom_middle','brick_center','brick_left','brick_left_bottom','brick_left_middle','brick_middle','brick_right','brick_right_bottom','brick_right_middle','brick_top']
global decor_list
decor_list = ['crate','crates','crates_2','tree','tree_0','tree_1','tree_2','tree_3','tree_4','tree_5','thin_tree','weapon_stand','pillar','torch_r','torch_l']

def normalize(num,amount):
    """
    What: Decays `num` toward zero by a fixed step, used for friction/
    easing (e.g. slowing horizontal slide, cooldown timers).

    How: If `num` is already within `amount` of zero, snaps it to exactly
    0. Otherwise subtracts `amount` from a positive value or adds
    `amount` to a negative value, moving it one step closer to zero.
    """
    if abs(num) < amount:
        num = 0
    elif num < 0:
        num += amount
    elif num > 0:
        num -= amount
    return num

def cap(num,amount):
    """What/How: Clamps `num` symmetrically to the range
    [-amount, amount], used to limit max slide speed."""
    if num > amount:
        num = amount
    if num < -amount:
        num = -amount
    return num

def maximum(num,amount):
    """What/How: Returns `num`, but never more than `amount` (i.e. an
    upper clamp with no lower bound)."""
    if num > amount:
        num = amount
    return num

def minimum(num,amount):
    """What/How: Returns `num`, but never less than `amount` (i.e. a
    lower clamp with no upper bound)."""
    if num < amount:
        num = amount
    return num

def Text2List(Text,Divider,intmode=False):
    """
    What: Splits a delimited string into a list, similar to str.split(),
    used to parse the custom map file format.

    How: Walks the string character by character, accumulating into
    `Current` until the `Divider` character is seen, at which point
    `Current` is appended to `List` (converted to int first if
    intmode=True and the conversion succeeds, otherwise left as a string)
    and reset. Note: like str.split(), this means Text must end with a
    trailing Divider for the final segment to be captured.
    """
    List = []
    Current = ''
    for char in Text:
        if char != Divider:
            Current += char
        else:
            if intmode == True:
                try:
                    List.append(int(Current))
                except:
                    List.append(Current)
            else:
                List.append(Current)
            Current = ''
    return List

def nearby_tiles(x,y,tiles):
    """
    What: Returns the solid collision rectangles for the 3x3 grid of tiles
    surrounding world position (x, y), for use as the `platforms` argument
    to PhysicsObject.Move().

    How: Converts (x, y) into tile-grid coordinates (each tile is 32x32
    px), then loops over the 3x3 neighborhood centered on that tile. For
    each neighboring cell present in the `tiles` dict, it checks whether
    any image name on that tile (minus its '.png' extension) is a known
    collidable tile type (module-level `collision_types`); if so, a
    [x*32, y*32, 32, 32] rect entry is added for it and the search moves
    on to the next cell (break) rather than adding the same tile twice.
    Limiting the check to a 3x3 neighborhood (instead of the whole level)
    keeps per-frame collision checks cheap.
    """
    x_loc = int(round(x/32,0))
    y_loc = int(round(y/32,0))
    tile_list = []
    for y in range(3):
        for x in range(3):
            loc = str(x_loc+x-1) + ';' + str(y_loc+y-1)
            if loc in tiles:
                for tile in tiles[loc][0]:
                    if tile[:-4] in collision_types:
                        tile_list.append([tiles[loc][1]*32,tiles[loc][2]*32,32,32])
                        break
    return tile_list

def load_map(name):
    """
    What: Loads and parses a level's text map file into the tile map,
    spawned items, decor placements, ninja spawn point, and level bounds.

    How: Reads the raw text and splits it on '=' into individual tile
    entries, then splits each tile entry on ';' (int-typed) to get
    [image_list_string, tile_x, tile_y], and further splits the image
    list on '+' since a single tile cell can stack multiple layered
    images. It then scans each tile's image list for special markers:
    images matching item_list ('lollipop.png'/'human.png') are pulled out
    into the `items` list (with a random initial bob-offset for
    lollipops); images matching the module-level `decor_list` are pulled
    into `decor`; a 'spawn.png' marker sets the ninja's spawn point.
    Matched special images are removed from the tile's image list (via
    index collection in `delete`, removed in reverse order to keep
    indices valid); any tile with images remaining after that is kept in
    `tile_map` (keyed by "x;y") as actual drawable/collidable level
    geometry. While scanning, it also tracks the min/max tile coordinates
    seen to compute the level's [left, top, right, bottom] pixel bounds
    (`edges`), used later for camera/cloud generation and the void/fall-
    death boundary. Returns (tile_map, items, decor, spawn, edges).
    """
    file = open('data/maps/' + name + '.txt','r')
    map_data = file.read()
    file.close()
    tiles = Text2List(map_data,'=')
    items = []
    decor = []
    item_list = ['lollipop.png','human.png']
    n = 0
    for tile in tiles:
        tiles[n] = Text2List(tile,';',True)
        n += 1
    for tile in tiles:
        tile[0] = Text2List(tile[0],'+')
    tile_map = {}
    spawn = [0,0]
    # left, top, right, bottom
    edges = [99999,99999,-99999,-99999]
    for tile in tiles:
        delete = []
        n = 0
        for img in tile[0]:
            if img in item_list:
                delete.append(n)
                items.append([img, tile[1]*32, tile[2]*32, random.randint(0,6)-3])
            if img[:-4] in decor_list:
                delete.append(n)
                decor.append([img, tile[1]*32, tile[2]*32])
            if img == 'spawn.png':
                delete.append(n)
                spawn = [tile[1]*32+12,tile[2]*32+17]
            n += 1
        delete.sort(reverse=True)
        for img in delete:
            tile[0].pop(img)
        if tile[0] != []:
            tile_map[str(tile[1]) + ';' + str(tile[2])] = tile
        if tile[2]*32 > edges[3]:
            edges[3] = tile[2]*32
        if tile[2]*32 < edges[1]:
            edges[1] = tile[2]*32
        if tile[1]*32 > edges[2]:
            edges[2] = tile[1]*32
        if tile[1]*32 < edges[0]:
            edges[0] = tile[1]*32
    return tile_map, items, decor, spawn, edges

def line_collide(start, end, tiles):
    """
    What: Casts a ray between two points and reports whether any solid
    tile blocks the straight line between them. Used for the stealth
    line-of-sight check between an NPC and the ninja.

    How: Computes a per-step direction vector (rate_x, rate_y) normalized
    so the larger of |dis_x|/|dis_y| dominates step size, then walks the
    ray in fixed 16px increments, checking at each step whether the
    tile at the current (x, y) (converted to tile-grid coordinates) is a
    known collidable type (module-level `collision_types`); if so,
    `hit` is set True (meaning the line of sight is blocked). Note the
    stepping loop's exit condition only checks proximity to the `end`
    point (breaking once within 30px on both axes) and does not itself
    break upon finding a hit, so it keeps sampling along the full ray
    even after `hit` becomes True. Returns the final `hit` boolean.
    """
    x = start[0]
    y = start[1]
    dis_x = end[0]-start[0]
    dis_y = end[1]-start[1]
    rate_x = dis_x / (abs(dis_x) + abs(dis_y))
    rate_y = dis_y / (abs(dis_x) + abs(dis_y))
    hit = False
    while True:
        x += rate_x * 8
        y += rate_y * 8
        if abs(end[0] - x) <= 30:
            if abs(end[1] - y) <= 30:
                break
        target = str(int(round(x/32,0))) + ';' + str(int(round(y/32,0)))
        if target in tiles:
            for img in tiles[target][0]:
                if img[:-4] in collision_types:
                    hit = True
                    break
    return hit

def gen_clouds(edges):
    """
    What: Randomly scatters background cloud sprites across (and a bit
    beyond) the playable level area, at several parallax depths.

    How: Expands the level's pixel bounds (`edges`) outward by 320px on
    each side to give clouds room to exist just off-screen at level
    edges, and computes the resulting area. For each of 3 depth layers
    (depth = 4, 3, 2 — deeper values scroll slower, since depth is later
    used as a scroll-speed divisor), it spawns a number of clouds
    proportional to the level's area (area / (1024*90)), each a random
    cloud sprite placed at a random position within the expanded bounds,
    tagged with its depth. Returns the list of
    [cloud_name, x, y, depth] entries.
    """
    cloud_list = ['cloud_0','cloud_1','cloud_2','cloud_3']
    x = edges[0]
    y = edges[1]
    x -= 320
    y -= 320
    size_x = edges[2]-edges[0]
    size_y = edges[3]-edges[1]
    size_x += 640
    size_y += 640
    area = size_x * size_y
    clouds = []
    for depth in range(3):
        depth = 4-depth
        for i in range(int(area/(1024*90))):
            clouds.append([random.choice(cloud_list),random.randint(x,x+size_x)/depth,random.randint(y,y+size_y)/depth,depth])
    return clouds

level, items, decor, spawn, edges = load_map('level_1')
clouds = gen_clouds(edges)
void = edges[3]+32
current_level = 1

# Audio ------------------------------------------------------ #
# What: Loads every sound effect and NPC voice line (jump, wall-slide,
# bomb poof, invisibility poof, footsteps, ambience, music, and the
# "spotted"/surprised VO lines) and sets their playback volumes.
# How: Most sounds are one-shot pygame.mixer.Sound objects played on
# demand; a couple (ambience, the slide-on-wall loop, music) are started
# looping (-1) once, right before the main loop begins, and are simply
# left running/paused rather than replayed each frame.
poof_sound = pygame.mixer.Sound('data/SFX/poof.wav')
bomb_sound = pygame.mixer.Sound('data/SFX/bomb_poof.wav')
click_sound = pygame.mixer.Sound('data/SFX/click.wav')
slide_sound = pygame.mixer.Sound('data/SFX/slide.wav')
eat_sound = pygame.mixer.Sound('data/SFX/eat.wav')
bounce_sound = pygame.mixer.Sound('data/SFX/bounce.wav')
jump_sound = pygame.mixer.Sound('data/SFX/jump.wav')
grass_0_sound = pygame.mixer.Sound('data/SFX/grass_0.wav')
grass_1_sound = pygame.mixer.Sound('data/SFX/grass_1.wav')
stone_0_sound = pygame.mixer.Sound('data/SFX/stone_0.wav')
stone_1_sound = pygame.mixer.Sound('data/SFX/stone_1.wav')
poof_sound = pygame.mixer.Sound('data/SFX/poof.wav')
ambience_sound = pygame.mixer.Sound('data/SFX/ambience.wav')
music = pygame.mixer.Sound('data/music/main.wav')
music.set_volume(0.15)
slide_channel = pygame.mixer.Channel(31)
slide_sound.set_volume(0.15)
bomb_sound.set_volume(0.4)
jump_sound.set_volume(0.3)
stone_0_sound.set_volume(0.3)
stone_1_sound.set_volume(0.3)
click_sound.set_volume(0.3)
VOs = {}
VO_list = ['hey','huh_1','huh_2','I_cant_see_him','stop','umm','what','what_are_you_doing','where_did_he_go','hehe','you_cant_see_me','Im_gone','oh_no','stop_staring','dont_look']
for sound in VO_list:
    VOs[sound] = pygame.mixer.Sound('data/vo/' + sound + '.wav')
# Variables -------------------------------------------------- #
# What: Initializes all per-run game state read/written by the main
# loop: the ninja entity and its physics/input flags, the camera scroll,
# ability cooldowns and timers, health, win/lose/fade sequencing, the
# level-intro text box, and the running lists of particles/bombs.
# How: Plain module-level variables and lists/dicts rather than a class,
# so the main loop can mutate them directly each frame; they get reset
# to fresh values whenever a level is (re)loaded (see the win/lose GUI
# logic further down).
ninja = entities.entity(spawn[0],spawn[1],8,15)
ninja_gravity = 0
ninja_slide = 0
right = False
left = False
ninja_direction = 'r'
ninja_ground_timer = 0
can_double_jump = True
global scroll_x, scroll_y
scroll_x = 0
scroll_y = 0
right_cooldown = 0
left_cooldown = 0
wait_to_jump = 0
zoom_out = False
zoom_level = 1
invisibility_timer = 0
opacity = 255
bombs = []
particles = []
health = 300
invisible_areas = []
expressions = [[1,216,10,2000]]    #[['twitter_2',216,10,2000]]
win = 0
lose = 0
loss_message = ''
loss_messages = ['Great, you\'ve made a scene.','You\'ve drawn too much attention.','He\'s staring at you...','*INTERNAL SCREAMING*']
fade = 0
bomb_cooldown = 0
jump_name = 'UP'
arrow_keys_name = 'arrow keys'
x_name = 'X'
c_name = 'C'

text_box = ['Use the ' + arrow_keys_name + ' to move.',160]
level_text = {1:'Use the ' + arrow_keys_name + ' to move.',2:'Use ' + jump_name + ' to jump. Try wall jumping and double jumping.',3:'Use ' + x_name + ' to go invisible so people don\'t stare at you.',4:'Surround people in smoke using ' + c_name + ' so you go unseen.',5:'Swirly like lollipops.',6:'Sticky like lollipops.',7:'Flamable like lollipops.'}
particle_animations = []


ambience_sound.play(-1)
slide_channel.play(slide_sound,-1)
music.play(-1)
# Loop ------------------------------------------------------- #
# Main game loop.
# What: Runs the entire per-frame simulation and rendering for gameplay:
#   camera scroll, background, decor, particle animations, item/NPC
#   stealth logic, ninja movement/animation, bombs, generic particles,
#   visible tile drawing, floating expression icons, keyboard input,
#   the small pop-up GUI (cooldowns/text box/win/lose banners), and the
#   fade transition — in that order, once per frame, at 40 FPS.
# How: State lives in plain module-level variables/lists updated in place
#   each iteration (no fixed timestep beyond mainClock.tick(40)); drawing
#   happens directly into the low-res `Display` surface, which is scaled
#   up to the real window size and flipped at the end of the loop body.
while True:
    # Background ----------------------------------------------- #
    # What: Clears the frame and recomputes the scrolling camera offset.
    # How: `Display` itself is (re)created each frame sized by
    # `zoom_level` (300x200 at zoom_level 1.0, larger when zoomed out) so
    # that more of the level is visible; it goes through exactly one
    # scale, up to the real window at the very end of the loop (see
    # Present Frame), same as at zoom_level 1.0 — there's no separate
    # intermediate downscale, which would otherwise blur or double-alias
    # the world content on top of that final upscale. GUI elements drawn
    # later size/anchor themselves off Display's current (zoom-dependent)
    # dimensions rather than assuming a fixed 300x200, so the HUD stays
    # pixel-crisp and correctly positioned at any zoom level.
    # scroll_x/scroll_y ease a fraction of the way toward centering the
    # ninja on Display each frame (rather than snapping instantly),
    # giving smooth camera follow; the half-width/half-height used for
    # that centering come from Display's current size rather than being
    # fixed.
    world_width = int(300*zoom_level)
    world_height = int(200*zoom_level)
    Display = pygame.Surface((world_width,world_height))
    Display.fill(SKY)

    m_x = int((ninja.x-(scroll_x+world_width/2))/10)
    m_y = int((ninja.y-(scroll_y+world_height/2))/10)
    scroll_x += m_x
    scroll_y += m_y

    # Clouds ----------------------------------------------------- #
    # What: Draws background clouds with a parallax effect.
    # How: Each cloud's screen position divides scroll_x/scroll_y by its
    # stored depth, so higher-depth (further away) clouds move less than
    # the foreground, simulating distance.
    for cloud in clouds:
        Display.blit(cloud_index[cloud[0]],(cloud[1]-scroll_x/cloud[3],cloud[2]-scroll_y/cloud[3]))
    
    # Decor -------------------------------------------------------- #
    # What: Draws static decoration sprites (crates, trees, torches, etc.)
    # and spawns ambient spark particles from lit torches near the camera.
    # How: For decor within 200px of the camera center, torch tiles emit
    # a few colored spark particles per frame (direction depends on
    # whether it's a left- or right-facing torch); every decor tile is
    # then blitted at its world position offset by the camera scroll.
    for thing in decor:
        if abs(thing[1]-(scroll_x+150)) < 200:
            if abs(thing[2]-(scroll_y+150)) < 200:
                if thing[0] == 'torch_r.png':
                    for i in range(3):
                        particles.append([thing[1]+26,thing[2]+14,(random.randint(0,20)-20)/20,(random.randint(0,10)-10)/10,random.choice([(225,176,62),(214,78,78)]),True,random.randint(10,20),1,'spark'])
                if thing[0] == 'torch_l.png':
                    for i in range(3):
                        particles.append([thing[1]+6,thing[2]+14,(random.randint(0,20))/20,(random.randint(0,10)-10)/10,random.choice([(225,176,62),(214,78,78)]),True,random.randint(10,20),1,'spark'])
        Display.blit(tile_database[thing[0]],(thing[1]-scroll_x,thing[2]-scroll_y))

    # Particle Animations ------------------------------------------ #
    # What: Advances and draws one-shot sprite-sheet effect animations
    # (jump dust, wall-jump dust, turn-around poof) queued in
    # particle_animations.
    # How: Each entry is [instance_key, animation_object, flip_flag].
    # play() is called each frame to draw+advance it; once a non-looping
    # animation finishes, entities.animation.play() deletes its internal
    # state, so the next play() call raises KeyError here, which is used
    # as the signal to remove the finished entry from particle_animations.
    for animation in particle_animations:
        try:
            animation[1].play(animation[0],Display,animation[2],True,[-scroll_x,-scroll_y])
        except KeyError:
            particle_animations.remove(animation)
    
    # Items ---------------------------------------------------------- #
    # What: Draws/updates collectible lollipops and human NPC "watchers",
    # and determines whether the ninja is currently visible and/or being
    # stared at (the core stealth mechanic).
    # How: ninja_visible starts True and is set False if the ninja is
    # mid-invisibility fade, standing in a bomb-smoke invisible_area, or
    # currently in a win/lose sequence. Lollipops bob up and down via a
    # sine-like triangle wave (item[3]) and trigger `win` on overlap with
    # the ninja. Humans track a `can_see`/"was seen" flag pair per NPC
    # (item[4]/item[5]) so voice-line/expression reactions only fire on
    # the *transition* into being confused (losing sight due to smoke) or
    # shocked (spotting the visible ninja via an unobstructed line_collide
    # check), not every single frame the state holds.
    ninja_visible = True
    
    if opacity != 255:
        ninja_visible = False
    
    for r in invisible_areas:
        if ninja.obj.rect.colliderect(r):
            ninja_visible = False

    if (win > 0) or (lose > 0):
        ninja_visible = False
    
    stared_at = False
    for item in items:
        if item[0] == 'lollipop.png':
            item[3] += 0.125
            if item[3] > 3:
                item[3] = -3
            if item[3] > 0:
                y_change = item[3]
            else:
                y_change = -item[3]
            itemR = pygame.Rect(item[1]+14,item[2]+11,5,10)
            if ninja.obj.rect.colliderect(itemR):
                win = 160
                items.remove(item)
                eat_sound.play()
            width = tile_database[item[0]].get_width()
            height = tile_database[item[0]].get_height()
            Display.blit(tile_database[item[0]],(item[1]-scroll_x+(16-int(width/2)),item[2]-scroll_y+(16-int(height/2)-round(y_change,0))))
        elif item[0] == 'human.png':
            if len(item) == 4:
                item.append(False)
                item.append(False)
            can_see = True
            itemR = pygame.Rect(item[1]+12,item[2]+7,7,17)
            for r in invisible_areas:
                if r.colliderect(itemR):
                    can_see = False
                    if item[5] == True:
                        VOs[random.choice(['huh_1','huh_2','I_cant_see_him','umm','what','where_did_he_go'])].play()
                        expressions.append(['confusion',item[1]+11,item[2],400])
                    item[5] = False
            if can_see == True:
                item[5] = True
            if can_see == True:
                if ninja_visible == True:
                    if line_collide([item[1],item[2]], [ninja.x,ninja.y], level) == False:
                        stared_at = True
                        if item[4] == False:
                            item[4] = True
                            VOs[random.choice(['huh_1','huh_2','hey','umm','stop','what_are_you_doing'])].play()
                            expressions.append(['shock',item[1]+14,item[2],400])
                    else:
                        item[4] = False
                else:
                    item[4] = False
            else:
                item[4] = False
            width = tile_database[item[0]].get_width()
            height = tile_database[item[0]].get_height()
            img = tile_database[item[0]].copy()
            if item[1] > ninja.x:
                img = pygame.transform.flip(img, True, False)
            Display.blit(img,(item[1]-scroll_x+(16-int(width/2)),item[2]-scroll_y+15))
                    
    invisible_areas = []
    
    if stared_at == True:
        health -= 2
        if health < 10:
            health = 10
            lose = 160
            loss_message = random.choice(loss_messages)
            VOs[random.choice(['oh_no','stop_staring','dont_look'])].play()
    else:
        health += 2
        if health > 300:
            health = 300

    if ninja.y > void:
        if lose == 0:
            lose = 160
            loss_message = 'Why have you fallen?'

    if invisibility_timer == 160:
        VOs[random.choice(['hehe','you_cant_see_me','Im_gone'])].play()
    # Ninja ------------------------------------------------------------ #
    # What: Handles the ninja's health drain/regen from being stared at,
    # fall-death, jump/wall-jump/double-jump execution, invisibility fade
    # timing, horizontal movement input, gravity, collision-resolved
    # movement, and finally picks + draws the correct sprite/animation
    # for the ninja's current state (standing, jumping, wall-sticking,
    # running, or eating on win), including footstep dust particles
    # while running.
    # How: A buffered `wait_to_jump` timer (set on key-press) lets a jump
    # register slightly before landing/leaving a wall for more forgiving
    # controls; whether it becomes a normal jump, a wall-jump, or an
    # airborne double-jump depends on the `air`/`wall` flags computed
    # from last frame's collision result plus the `can_double_jump` flag,
    # which is refilled whenever the ninja touches ground or a wall and
    # spent the moment it's used mid-air.
    # Horizontal speed (`ninja_slide`) is eased with normalize()/cap() for
    # acceleration/friction/max-speed rather than being set directly.
    # Movement + collision is delegated to entity.move() using the
    # 3x3-neighborhood solids from nearby_tiles(); the resulting
    # collision flags (top/bottom/left/right) drive both physics (landing
    # resets gravity, wall contact enables wall-slide) and sprite choice.
    if wait_to_jump != 0:
        if air == False:
            ninja_gravity = -3.5
            can_double_jump = True
            wait_to_jump = 0
            jump_sound.play()
            particle_animations.append([jump_animation.start(ninja.x,ninja.y-1),jump_animation,False])
        elif wall == True:
            ninja_gravity = -2.7
            can_double_jump = True
            slide_channel.pause()
            if ninja_direction == 'r':
                ninja_direction = 'l'
                ninja_slide = -13
                right_cooldown = 16
                particle_animations.append([wall_jump_animation.start(ninja.x-8,ninja.y+2),wall_jump_animation,False])
            else:
                ninja_direction = 'r'
                ninja_slide = 13
                left_cooldown = 16
                particle_animations.append([wall_jump_animation.start(ninja.x,ninja.y+2),wall_jump_animation,True])
            wait_to_jump = 0
            jump_sound.play()
        elif can_double_jump == True:
            ninja_gravity = -3.5
            can_double_jump = False
            wait_to_jump = 0
            jump_sound.play()
            particle_animations.append([jump_animation.start(ninja.x,ninja.y-1),jump_animation,False])

    if invisibility_timer > 0:
        invisibility_timer -= 1
        if invisibility_timer > 170:
            opacity -= 15
            if opacity < 100:
                opacity = 100
        if invisibility_timer <= 130:
            opacity += 15
            if opacity > 255:
                opacity = 255

    right_cooldown = normalize(right_cooldown,1)
    left_cooldown = normalize(left_cooldown,1)
    if (win == 0) and (lose == 0):
        if right_cooldown == 0:
            if right == True:
                ninja_slide += 0.5
                ninja_direction = 'r'
                if air == True:
                    ninja_slide -= 0.125
        if left_cooldown == 0:
            if left == True:
                ninja_slide -= 0.5
                ninja_direction = 'l'
                if air == True:
                    ninja_slide += 0.125

    ninja_slide = normalize(ninja_slide,0.25)
    ninja_slide = cap(ninja_slide,4)
    
    ninja_movement = [ninja_slide,ninja_gravity]
    ninja_gravity += 0.25
    if ninja_gravity > 5:
        ninja_gravity = 5
    
    ninja_collisions = ninja.move(ninja_movement,nearby_tiles(ninja.x,ninja.y,level))

    try:
        tile_type = level[str(int((ninja.x+22)/32)) + ';' + str(int((ninja.y+22)/32))][0][0]
    except:
        tile_type = None
    
    air = True
    wall = False
    running = False

    ninja_ground_timer += 1
    
    if ninja_collisions['bottom'] == True:
        ninja_ground_timer = 0
        ninja_gravity = 0.75
        can_double_jump = True
    if ninja_ground_timer < 3:
        air = False
    if win != 0:
        ninja_img = ninja_eat
    elif (ninja_collisions['right'] == True) and (ninja_ground_timer >= 3):
        ninja_gravity = maximum(ninja_gravity,1.5)
        ninja_img = ninja_wall
        wall = True
        can_double_jump = True
        if right == True:
            ninja_slide = 0.875
    elif (ninja_collisions['left'] == True) and (ninja_ground_timer >= 3):
        ninja_gravity = maximum(ninja_gravity,1.5)
        ninja_img = pygame.transform.flip(ninja_wall,True,False)
        wall = True
        can_double_jump = True
        if left == True:
            ninja_slide = -0.875
    elif air == True:
        if ninja_direction == 'r':
            ninja_img = ninja_jump
        else:
            ninja_img = pygame.transform.flip(ninja_jump,True,False)
    elif ninja_movement[0] == 0:
        if ninja_direction == 'r':
            ninja_img = ninja_stand
        else:
            ninja_img = pygame.transform.flip(ninja_stand,True,False)
    else:
        running = True
        ninja.update_animation(ninja_run,ninja_run_key)
        if ninja_direction == 'r':
            ninja_run.play(ninja_run_key,Display,False,True,[-4-scroll_x,-3-scroll_y],opacity)
        else:
            ninja_run.play(ninja_run_key,Display,True,True,[-4-scroll_x,-3-scroll_y],opacity)
    if running == False:
        ninja_run.reset(ninja_run_key)
        ninja_img.set_alpha(opacity)
        Display.blit(ninja_img,(ninja.x-4-scroll_x,ninja.y-3-scroll_y))
    elif random.randint(1,5) == 1:
        if tile_type != None:
            if (tile_type[:5] == 'grass') or (tile_type[:4] == 'dirt'):
                random.choice([grass_0_sound,grass_1_sound]).play()
                if ninja_direction == 'r':
                    for i in range(4):
                        particles.append([ninja.x+8,ninja.y+14,(random.randint(0,20))/20,(random.randint(10,25)-25)/10,random.choice([(51,120,115),(106,183,115)]),True,random.randint(10,20),1,'spark'])
                else:
                    for i in range(4):
                        particles.append([ninja.x+8,ninja.y+14,(random.randint(0,20)-20)/20,(random.randint(10,25)-25)/10,random.choice([(51,120,115),(106,183,115)]),True,random.randint(10,20),1,'spark'])
    if wall == False:
        slide_channel.pause()
    elif ninja_gravity > 0:
        slide_channel.unpause()
        
    # Bombs -------------------------------------------------------- #
    # What: Simulates thrown smoke bombs: each bounces off walls/floor/
    # ceiling, decays its horizontal speed and gains gravity over time,
    # emits a smoke puff and creates a temporary invisible_area (blocking
    # NPC line-of-sight) once it's about to detonate, and expires after a
    # fixed lifetime.
    # How: Each bomb entry is [x, y, x_speed, y_speed, life_remaining]. A
    # fresh, throwaway PhysicsObject is created every frame purely to
    # reuse its Move()/collision-resolution logic against nearby tiles;
    # wall hits invert x_speed (bounce + sound), floor hits invert and
    # dampen y_speed while decaying x_speed towards 0 (settling), ceiling
    # hits invert y_speed. Once life_remaining drops to <=200 (out of an
    # initial 240), it starts spawning smoke particles and adding a
    # rectangle to invisible_areas every frame; the bomb is removed once
    # life_remaining reaches 0.
    for bomb in bombs:
        obj = entities.PhysicsObject(bomb[0],bomb[1],3,3)
        collisions = obj.Move([bomb[2],bomb[3]],nearby_tiles(bomb[0],bomb[1],level))
        if (collisions['left'] == True) or (collisions['right'] == True):
            bomb[2] = -bomb[2]
            bounce_sound.play()
        if collisions['bottom'] == True:
            bomb[3] = int(-bomb[3] * 0.3)
            bomb[2] = normalize(bomb[2],1)
        if collisions['top'] == True:
            bomb[3] = -bomb[3]
            bounce_sound.play()
        bomb[0] = obj.x
        bomb[1] = obj.y
        bomb[4] -= 1
        bomb[2] = normalize(bomb[2],0.05)
        bomb[3] += 0.25
        if bomb[3] > 4:
            bomb[3] = 4
        if bomb[4] <= 0:
            bombs.remove(bomb)
        if bomb[4] == 200:
            bomb_sound.play()
        if bomb[4] <= 200:
            invisible_areas.append(pygame.Rect(bomb[0]-30,bomb[1]-30,63,33))
            for i in range(5):
                size = random.randint(1,24)
                # x, y, x momentum, y momentum, color, physics, duration, size, type
                particles.append([bomb[0]+random.randint(0,3),bomb[1]+random.randint(0,3)-int(size/2),random.randint(0,4)-2,random.randint(1,3)-3,random.choice([(222,208,184),(230,222,208),(206,184,138)]),True,random.randint(5,30),size,'smoke'])
        Display.blit(bomb_img,(bomb[0]-scroll_x,bomb[1]-scroll_y))

    # Particles ------------------------------------------------------ #
    # What: Generic simple-physics particle system driving three visual
    # effect types — 'spark' (torch embers/footstep dust), 'smoke' (bomb
    # puffs that grow and fade), and 'poof' (invisibility burst) — each
    # drawn as a small solid-color square.
    # How: Each particle is
    # [x, y, x_speed, y_speed, color, has_physics, life, size, type].
    # If has_physics is True, movement goes through a throwaway
    # PhysicsObject (so particles like sparks can bounce/rest on tiles);
    # otherwise position is updated by simple x/y += speed. Per-type logic
    # then tweaks speed decay/gravity and, for 'smoke', randomly grows the
    # particle's size while fading it out (particle[6] doubles as a
    # pseudo-alpha/life counter here, particle[7] as size). A particle is
    # removed once its life counter runs out, or (for physics particles)
    # immediately once it comes to rest on the ground.
    for particle in particles:
        if particle[5] == False:
            particle[0] += particle[2]
            particle[1] += particle[3]
        else:
            obj = entities.PhysicsObject(particle[0],particle[1],1,1)
            collisions = obj.Move([particle[2],particle[3]],nearby_tiles(particle[0],particle[1],level))
            particle[0] = obj.x
            particle[1] = obj.y
        if particle[8] == 'smoke':
            particle[2] = normalize(particle[2],0.05)
            particle[3] += 0.2
            if random.randint(1,2) == 1:
                particle[7] -= 1
                particle[6] += 5
            if particle[7] < 1:
                particle[7] = 1
                particle[6] -= 10
        if particle[8] == 'poof':
            particle[3] = normalize(particle[3],0.005)
            particle[2] = normalize(particle[2],0.005)
            particle[3] -= 0.005
        if particle[8] == 'spark':
            particle[3] = normalize(particle[3],0.02)
            particle[2] = normalize(particle[2],0.02)
            particle[3] += 0.15
        if particle[3] > 3:
            particle[3] = 3
        s = pygame.Surface((particle[7],particle[7]))
        s.fill(particle[4])
        Display.blit(s,(particle[0]-scroll_x-int(particle[7]/2),particle[1]-scroll_y-int(particle[7]/2)))
        particle[6] -= 1
        if particle[6] < 0:
            particles.remove(particle)
        elif particle[5] == True:
            if collisions['bottom'] == True:
                particles.remove(particle)

    # Tiles ------------------------------------------------------- #
    # What: Draws the portion of the level's solid tile geometry currently
    # within the camera view.
    # How: Iterates a tile window sized to cover Display (its current,
    # zoom-dependent pixel size / 32px, plus a margin) centered on the
    # current scroll position, looks each coordinate up directly in the
    # `level` dict (O(1), avoiding a full scan of the whole map every
    # frame), and draws every image layered on that tile. The window is
    # recomputed from world_width/world_height (rather than a fixed
    # 12x9) so tiles keep covering the whole view when zoomed out; at
    # zoom_level 1.0 this still works out to the original 12x9. Grass
    # tiles are drawn 5px higher than their stored position, purely as a
    # small visual tweak to fake taller grass blades overlapping the
    # tile above.
    tiles_x = int(world_width/32) + 3
    tiles_y = int(world_height/32) + 3
    visible_tiles = []
    for y in range(tiles_y):
        for x in range(tiles_x):
            target_x = x-1 + int(scroll_x/32)
            target_y = y-1 + int(scroll_y/32)
            target = str(target_x) + ';' + str(target_y)
            if target in level:
                visible_tiles.append(level[target])
    for tile in visible_tiles:
        for img in tile[0]:
            if img[:5] != 'grass':
                Display.blit(tile_database[img],(tile[1]*32-scroll_x,tile[2]*32-scroll_y))
            else:
                Display.blit(tile_database[img],(tile[1]*32-scroll_x,tile[2]*32-5-scroll_y))

    # Expressions ---------------------------------------------------- #
    # What: Fades out and removes timed floating reaction-icon entries
    # (e.g. the shock/confusion faces queued when an NPC notices/loses the
    # ninja). Note the actual icon drawing is currently commented out
    # below, so this block only advances/expires their timers today.
    # How: Each expression is [icon_name, x, y, life]. Once life drops to
    # <=400 it starts drifting upward (y -= 0.25/frame); life always ticks
    # down by 15/frame, and the entry is discarded once life < 0.
    for expression in expressions:
        if expression[3] <= 400:
            expression[2] -= 0.25
        expression[3] -= 15
        # img = expression_index[expression[0]].copy()
        # img.set_alpha(minimum(maximum(expression[3],255),0))
        # Display.blit(img,(expression[1]-scroll_x,expression[2]-scroll_y))
        if expression[3] < 0:
            expressions.remove(expression)

   
    
    # Buttons ---------------------------------------------------------- #
    # What: Handles all keyboard input for the frame: quitting, left/right
    # movement (with a directional turn-around dust effect), jump
    # buffering, invisibility-smoke activation (K_k), throwing a bomb
    # (K_j), and holding K_q to pull the camera back (zoom out), each
    # (except zoom) gated by (win == 0 and lose == 0) so input is ignored
    # during win/lose sequences.
    # How: Standard pygame event loop — KEYDOWN sets movement flags/timers
    # and triggers one-shot effects (sounds, particle bursts, VO lines,
    # turn animation) on the transition into a new direction; KEYUP clears
    # the corresponding movement flag. Invisibility and bomb-throw both
    # use a cooldown-style resource (invisibility_timer / bomb_cooldown)
    # that must be at 0 before the ability can be used again (otherwise a
    # click sound plays as feedback that the ability isn't ready). K_q
    # just sets a `zoom_out` hold flag that's eased toward a target zoom
    # level below, so the camera pulls back/in smoothly rather than
    # snapping.
    for event in pygame.event.get():
        if event.type == QUIT:
            pygame.quit()
            sys.exit()
        if event.type == KEYDOWN:
            if (win == 0) and (lose == 0):
                if event.key == K_d:
                    right = True
                    if ninja_direction == 'l':
                        left = False
                        particle_animations.append([turn_animation.start(ninja.x-4,ninja.y-1),turn_animation,True])
                if event.key == K_a:
                    left = True
                    if ninja_direction == 'r':
                        right = False
                        particle_animations.append([turn_animation.start(ninja.x-4,ninja.y-1),turn_animation,False])
            if event.key == K_w:
                if (win == 0) and (lose == 0):
                    wait_to_jump = 5
            if event.key == K_k:
                if (win == 0) and (lose == 0):
                    if invisibility_timer == 0:
                        invisibility_timer = 180
                        poof_sound.play()
                        for item in items:
                            if item[0] == 'human.png':
                                if item[4] == True:
                                    VOs[random.choice(['huh_1','huh_2','I_cant_see_him','umm','what','where_did_he_go'])].play()
                                    expressions.append(['confusion',item[1]+11,item[2],400])
                        for i in range(40):
                            size = random.randint(1,4)
                            particles.append([ninja.x+random.randint(0,8),ninja.y+random.randint(0,15)-int(size/2),(random.randint(0,20)-10)/20,(random.randint(0,10)-10)/10,(132,136,155),True,random.randint(20,40),size,'poof'])
                    else:
                        click_sound.play()
            if event.key == K_j:
                if (win == 0) and (lose == 0):
                    if bomb_cooldown == 0:
                        bomb_cooldown = 60
                        if ninja_direction == 'r':
                            bombs.append([ninja.x+4,ninja.y+4,5,-2,240])
                        else:
                            bombs.append([ninja.x+4,ninja.y+4,-5,-2,240])
                    else:
                        click_sound.play()
            if event.key == K_q:
                zoom_out = True
        if event.type == KEYUP:
            if event.key == K_d:
                right = False
            if event.key == K_a:
                left = False
            if event.key == K_q:
                zoom_out = False

    wait_to_jump = normalize(wait_to_jump,1)

    # What: Eases `zoom_level` toward a target each frame instead of
    # snapping, so pulling the camera back/in (K_q) looks smooth.
    # How: Simple lerp toward ZOOM_OUT_LEVEL while K_q is held, or back
    # toward 1.0 (no zoom) once released; consumed by Display's size
    # next frame (see the Background section).
    ZOOM_OUT_LEVEL = 3
    ZOOM_EASE = 0.1
    zoom_target = ZOOM_OUT_LEVEL if zoom_out == True else 1.0
    zoom_level += (zoom_target-zoom_level)*ZOOM_EASE
    
    # Update ------------------------------------------------------------ #
    # What: Applies a screen-squash "distortion" effect that intensifies
    # as the ninja's health (i.e. how long they've been stared at) drops.
    # How: Shrinks Display down to a smaller size proportional to
    # remaining health (health's 10-300 range maps onto a 0-100% fraction
    # of Display's *current* width, so the effect looks the same at any
    # zoom level rather than assuming a fixed 300px width), then
    # immediately scales it back up to its own current size; scaling down
    # then up through a smaller intermediate size introduces a blocky/
    # warped look that gets more pronounced as health falls, without
    # altering game logic.
    #Display = pygame.transform.scale(pygame.transform.scale(Display,(health,int(round(health * (2/3),0)))),(300,200))
    STARE_DISTORTION_STRENGTH = 0.5
    base_width = Display.get_width()
    base_height = Display.get_height()
    distort_fraction = (300 - (300-health)*STARE_DISTORTION_STRENGTH) / 300
    distort_width = minimum(int(round(base_width * distort_fraction, 0)),1)
    distort_height = int(round(distort_width * (2/3), 0))
    Display = pygame.transform.scale(pygame.transform.scale(Display,(distort_width,distort_height)),(base_width,base_height))

    # GUI ------------------------------------------------------------- #
    # What: Draws the win banner (lollipop + congratulatory text box,
    # then advances to the next level), the lose banner (random failure
    # message, then respawns at the level's start), the level-intro
    # dialogue text box, and the two ability-cooldown icons (bomb,
    # invisibility) with a draining overlay bar.
    # How: `win`/`lose` are countdown timers (set to 160 when triggered)
    # used both to drive a slide-in/slide-out animation for the banner
    # (via minimum()-based offsets keyed to specific timer values like
    # 155.2/141.4) and to sequence what happens as they tick down: at 100
    # the banner is considered "settled" (reset display window to 26
    # remaining), at 25 a fade-to-black begins, and at the final tick (1
    # for win, 1 for lose) the actual level transition/respawn happens
    # (loading the next map, or reloading the current one, respectively).
    # The cooldown icons draw a semi-transparent overlay rectangle whose
    # height is proportional to remaining cooldown time, visually
    # "draining" as the ability becomes available again; a checkmark-style
    # ready_img is drawn over an icon whenever its cooldown is fully 0.
    # The banner/text-box positions include a `gx` horizontal offset
    # (half the difference between Display's current, zoom-dependent
    # width and the original 300px design width) so they stay centered
    # at any zoom level; the bottom-anchored dialogue text box likewise
    # measures from Display.get_height() instead of a fixed 200. The
    # cooldown icons stay pinned to the top-left corner, which needs no
    # such adjustment.
    if win > 0:
        win -= 1
        gx = (Display.get_width()-300)/2
        Display.blit(lollipop_img,(78+gx,48-minimum(win-155.2,0)*10))
        Display.blit(textbox_img,(114+gx+minimum(win-141.4,0)*10,44))
        ShowText('The lollipop is delicious!',126+gx+minimum(win-141.4,0)*10,49,1,300,Font_0,Display,overflow='normal')
        ShowText('Level completed.',123+gx+minimum(win-141.4,0)*10,58,1,300,Font_0,Display,overflow='normal')
        if win == 100:
            win = 26
        if win == 25:
            fade = 100
        if win == 1:
            current_level += 1
            if current_level != 8:
                level, items, decor, spawn, edges = load_map('level_' + str(current_level))
                clouds = gen_clouds(edges)
                void = edges[3]+32
                text_box = [level_text[current_level],160]
                ninja = entities.entity(spawn[0],spawn[1],8,15)
                bombs = []
                particles = []
                can_double_jump = True
    if lose > 0:
        lose -= 1
        gx = (Display.get_width()-300)/2
        #Display.blit(lollipop_img,(78+gx,48-minimum(lose-155.2,0)*10))
        Display.blit(textbox_img,(114+gx+minimum(lose-141.4,0)*10,44))
        ShowText(loss_message,126+gx+minimum(lose-141.4,0)*10,49,1,300,Font_0,Display,overflow='normal')
        ShowText('You\'ve failed.',123+gx+minimum(lose-141.4,0)*10,58,1,300,Font_0,Display,overflow='normal')
        if lose == 1:
            level, items, decor, spawn, edges = load_map('level_' + str(current_level))
            clouds = gen_clouds(edges)
            void = edges[3]+32
            text_box = [level_text[current_level],160]
            ninja = entities.entity(spawn[0],spawn[1],8,15)
            bombs = []
            particles = []
            can_double_jump = True
        if lose == 100:
            lose = 26
        if lose == 25:
            fade = 100
    if text_box[1] > 0:
        if text_box[1] > 150:
            y = 10-(text_box[1]-150)
        elif text_box[1] < 10:
            y = text_box[1]
        else:
            y = 10
        text_box[1] -= 1
        gx = (Display.get_width()-300)/2
        Display.blit(textbox_img_2,(45+gx,Display.get_height()-y*3))
        ShowText(text_box[0],49+gx,Display.get_height()+4-y*3,1,211,Font_0,Display,overflow='normal')
    Display.blit(bomb_icon,(2,2))
    Display.blit(invisibility_icon,(2,22))
    if bomb_cooldown == 0:
        Display.blit(ready_img,(2,2))
    if invisibility_timer == 0:
        Display.blit(ready_img,(2,22))
    height = int((invisibility_timer/180)*16)
    cooldown_img_2 = pygame.Surface((16,height))
    cooldown_img_2.set_alpha(210)
    Display.blit(cooldown_img_2,(3,23+(16-height)))
    if bomb_cooldown > 0:
        bomb_cooldown -= 1
    height = int((bomb_cooldown/60)*16)
    cooldown_img = pygame.Surface((16,height))
    cooldown_img.set_alpha(210)
    Display.blit(cooldown_img,(3,3+(16-height)))

    # Fade ------------------------------------------------------------- #
    # What: Draws a black overlay whose opacity ramps up then back down,
    # used for the fade-to-black/fade-back-in transition between levels
    # or on respawn.
    # How: `fade` is a countdown from 100 to 0 set by the win/lose GUI
    # logic above. While fade > 50 (first half), alpha increases as fade
    # decreases (fading TO black); once fade <= 50 (second half), alpha
    # decreases as fade decreases (fading back FROM black). fade is
    # decremented by 2 per frame (so the whole transition takes ~50
    # frames), and the black overlay is only drawn while fade != 0. The
    # overlay is sized to Display's current dimensions (rather than a
    # fixed 300x200) so it fully covers the screen at any zoom level.
    black = pygame.Surface((Display.get_width(),Display.get_height()))
    if fade > 50:
        black.set_alpha(int((100-fade)*5.1))
    elif fade != 0:
        black.set_alpha(int(fade*5.1))
    if fade != 0:
        fade -= 2
        Display.blit(black,(0,0))
    # Present frame --------------------------------------------------- #
    # What: Presents the finished low-resolution frame to the real window
    # and paces the game to 40 FPS.
    # How: The whole frame was drawn onto the low-res `Display` surface
    # (300x200 at zoom_level 1.0, larger when zoomed out); it is scaled
    # up to the actual window size (WINDOWWIDTH x WINDOWHEIGHT) — the
    # only scale Display ever goes through — and blitted to `screen`,
    # then pygame.display.update() flips it to the monitor. mainClock.
    # tick(40) caps/paces the loop to 40 frames per second. Finally,
    # reaching current_level == 8 (i.e. the player has completed the
    # last level) breaks out of the main loop into the end-screen loop
    # below.
    screen.blit(pygame.transform.scale(Display,(WINDOWWIDTH,WINDOWHEIGHT)),(0,0))
    pygame.display.update()
    mainClock.tick(40)

    if current_level == 8:
        break

# End screen --------------------------------------------------------- #
# What: A minimal "game complete" screen shown after finishing the final
# level: a static black background with the lollipop image displayed,
# which the player can only exit by closing the window.
# How: A second infinite loop mirroring the structure of the main loop's
# render/flip/tick steps, but with no gameplay update logic — every frame
# it just clears to black, draws the lollipop sprite at a fixed position,
# handles the quit event, and presents/paces the frame the same way as
# the main loop above.
while True:
    Display.fill((0,0,0))
    Display.blit(lollipop_img,(260,150))
    #Display.blit(expression_index['twitter'],(4,184))
    for event in pygame.event.get():
        if event.type == QUIT:
            pygame.quit()
            sys.exit()
    screen.blit(pygame.transform.scale(Display,(WINDOWWIDTH,WINDOWHEIGHT)),(0,0))
    pygame.display.update()
    mainClock.tick(40)
    
    
