from pathlib import Path
from collections import Counter

import pygame


INK = "#302c35"
CREAM = "#fff1cf"
SHOP_ART = Path(__file__).resolve().parent / "assets" / "shop"
HOSPITAL_ART = Path(__file__).resolve().parent / "assets" / "hospital"


def load_shop_art(name, size):
    path = SHOP_ART / f"{name}.png"
    if path.is_file():
        source = pygame.image.load(str(path)).convert_alpha()
        return pygame.transform.scale(source, source.get_rect().fit(pygame.Rect((0, 0), size)).size)
    return None


def load_hospital_art(name, size):
    path = HOSPITAL_ART / f"{name}.png"
    if path.is_file():
        source = pygame.image.load(str(path)).convert_alpha()
        return pygame.transform.scale(source, source.get_rect().fit(pygame.Rect((0, 0), size)).size)
    return None


def label(surface, font, text, center, color):
    image = font.render(text, True, color)
    surface.blit(image, image.get_rect(center=center))


class Village:
    def __init__(self, game_map, ui):
        self.places = {
            obj.name: pygame.Rect(obj.x, obj.y, obj.width, obj.height)
            for obj in game_map.map_data.get_layer_by_name("Interactions")
        }
        for key, name, roof in (("hospital", "병원", "#659798"), ("shop", "상점", "#ab5d52")):
            r = self.places[key]
            game_map.walls.append(r)
            canvas = game_map.background
            if key == "hospital":
                exterior = load_hospital_art("exterior", r.size)
                if exterior is not None:
                    canvas.blit(exterior, exterior.get_rect(midbottom=r.midbottom))
                    label(canvas, ui.hint_font, name, (r.centerx,r.top-14), CREAM)
                    continue
            if key == "shop":
                exterior = load_shop_art("exterior", r.size)
                if exterior is not None:
                    canvas.blit(exterior, exterior.get_rect(midbottom=r.midbottom))
                    label(canvas, ui.hint_font, name, (r.centerx,r.top-14), CREAM)
                    continue
            pygame.draw.rect(canvas, INK, r, border_radius=5)
            pygame.draw.rect(canvas, "#e7ce9d", r.inflate(-8, -8))
            pygame.draw.polygon(canvas, roof, [(r.left-7,r.top+24), (r.left+9,r.top-8),
                                              (r.right-9,r.top-8), (r.right+7,r.top+24)])
            pygame.draw.rect(canvas, "#704b42", (r.centerx-16,r.bottom-30,32,30))
            label(canvas, ui.hint_font, name, (r.centerx,r.centery), INK)
        self.draw_gate(game_map.background, self.places["tower"])
        r = self.places["tower"]
        label(game_map.background, ui.hint_font, "타워", (r.centerx,r.bottom+15), CREAM)

    @staticmethod
    def draw_gate(canvas, rect):
        pygame.draw.ellipse(canvas, "#383148", rect)
        pygame.draw.ellipse(canvas, "#bd93ee", rect.inflate(-8,-8), 5)
        pygame.draw.ellipse(canvas, "#7354a0", rect.inflate(-22,-14), 2)

    def nearby(self, player):
        return next((key for key, rect in self.places.items()
                     if rect.inflate(48, 48).colliderect(player.rect)), None)


FLOOR_LAYOUT_1 = {
    # The village portal room is the circled room in the first-floor sketch.
    1: {"left": 3, "right": 2, "top": 4},
    2: {"left": 1, "bottom": 5},
    3: {"right": 1},
    4: {"bottom": 1},
    5: {"top": 2, "right": 6},
    6: {"left": 5, "right": 7},
    7: {"left": 6, "right": 8, "bottom": 9},
    8: {"left": 7},
    9: {"top": 7},
}

FLOOR_LAYOUT_2 = {
    # Room 1 is the circled arrival room on the right of the second-floor sketch.
    1: {"left": 2, "top": 8},
    2: {"left": 3, "right": 1},
    3: {"left": 5, "right": 2, "top": 4, "bottom": 6},
    4: {"bottom": 3},
    5: {"right": 3},
    6: {"top": 3, "bottom": 7},
    7: {"top": 6},
    8: {"bottom": 1},
}

FLOOR_LAYOUT_3 = {
    # Room 1 is the circled arrival room at the bottom of the third-floor sketch.
    1: {"top": 2},
    2: {"right": 3, "bottom": 1},
    3: {"left": 2, "top": 4},
    4: {"right": 6, "top": 5, "bottom": 3},
    5: {"bottom": 4},
    6: {"left": 4},
}

FLOOR_LAYOUT_10 = {
    1: {"top": 2},
    2: {"bottom": 1},
}

TOWER_LAYOUTS = {
    1: FLOOR_LAYOUT_1,
    2: FLOOR_LAYOUT_2,
    3: FLOOR_LAYOUT_3,
    4: FLOOR_LAYOUT_1,
    5: FLOOR_LAYOUT_2,
    6: FLOOR_LAYOUT_3,
    7: FLOOR_LAYOUT_1,
    8: FLOOR_LAYOUT_2,
    9: FLOOR_LAYOUT_3,
    10: FLOOR_LAYOUT_10,
}

# Keep the original name available for code that only needs the first floor.
TOWER_LAYOUT = TOWER_LAYOUTS[1]

BOSS_ROOMS = {
    1: 8,
    2: 5,
    3: 6,
    4: 8,
    5: 5,
    6: 6,
    7: 8,
    8: 5,
    9: 6,
    10: 2,
}

FLOOR_PORTALS = {}
for lower_floor in range(1, 10):
    upper_floor = lower_floor + 1
    lower_room = BOSS_ROOMS[lower_floor]
    FLOOR_PORTALS[(lower_floor, lower_room)] = (upper_floor, 1)
    FLOOR_PORTALS[(upper_floor, 1)] = (lower_floor, lower_room)

OPPOSITE_DOOR = {
    "left": "right",
    "right": "left",
    "top": "bottom",
    "bottom": "top",
}


class TowerRoom:
    """A plain tower room connected to another room by a wall door."""

    WALL_THICKNESS = 20

    def __init__(self, ui, room_number=2, door_sides=("left",), floor_number=1):
        self.width = max(1280, ui.screen_rect.width)
        self.height = max(800, ui.screen_rect.height)
        self.background = pygame.Surface((self.width,self.height))
        self.background.fill("#363346")
        for row in range(0,self.height,32):
            for col in range(-32 if row % 64 else 0,self.width,64):
                pygame.draw.rect(self.background,"#50495f",(col+1,row+1,62,30))
        self.room_number = room_number
        self.floor_number = floor_number
        self.walls = [
            pygame.Rect(0, 0, self.width, self.WALL_THICKNESS),
            pygame.Rect(0, self.height - self.WALL_THICKNESS,
                        self.width, self.WALL_THICKNESS),
            pygame.Rect(0, 0, self.WALL_THICKNESS, self.height),
            pygame.Rect(self.width - self.WALL_THICKNESS, 0,
                        self.WALL_THICKNESS, self.height),
        ]
        self.doors = {side: self._door_rect(side) for side in door_sides}
        for side, door in self.doors.items():
            self._draw_door(ui, side, door)

        self.floor_portal_target = FLOOR_PORTALS.get((floor_number, room_number))
        if self.floor_portal_target is not None:
            self.floor_portal = pygame.Rect(
                self.width // 2 - 35,
                self.height // 2 - 38,
                70,
                76,
            )
            Village.draw_gate(self.background, self.floor_portal)
            target_floor, _ = self.floor_portal_target
            label(
                self.background,
                ui.hint_font,
                f"{target_floor}층으로",
                (self.floor_portal.centerx, self.floor_portal.top - 18),
                CREAM,
            )

    def _door_rect(self, side):
        if side in ("left", "right"):
            x = 0 if side == "left" else self.width - 32
            return pygame.Rect(x, self.height // 2 - 44, 32, 88)
        if side in ("top", "bottom"):
            y = 0 if side == "top" else self.height - 32
            return pygame.Rect(self.width // 2 - 44, y, 88, 32)
        raise ValueError(f"지원하지 않는 문 방향: {side}")

    def _draw_door(self, ui, side, door):
        frame = door.inflate(10, 10)
        pygame.draw.rect(self.background, "#25212f", frame, border_radius=6)
        pygame.draw.rect(self.background, "#8a6548", door, border_radius=5)
        pygame.draw.rect(self.background, "#c29a68", door, 3, border_radius=5)
        if side in ("left", "right"):
            knob_x = door.right - 9 if side == "left" else door.left + 9
            knob = (knob_x, door.centery)
            label_pos = (70 if side == "left" else self.width - 70, door.top - 15)
        else:
            knob_y = door.bottom - 9 if side == "top" else door.top + 9
            knob = (door.centerx, knob_y)
            label_pos = (door.centerx, 70 if side == "top" else self.height - 70)
        pygame.draw.circle(self.background, "#e5c878", knob, 3)
        label(self.background, ui.hint_font, "문", label_pos, CREAM)

    def nearby_door(self, player_rect):
        return next((side for side, door in self.doors.items()
                     if door.inflate(64, 48).colliderect(player_rect)), None)

    def is_near_door(self, player_rect):
        return self.nearby_door(player_rect) is not None

    def position_inside_door(self, side):
        # Leave enough room for the 64px-wide player to clear the wall.
        distance = self.WALL_THICKNESS + 40
        door = self.doors[side]
        if side == "left":
            return distance, door.centery
        if side == "right":
            return self.width - distance, door.centery
        if side == "top":
            return door.centerx, distance
        return door.centerx, self.height - distance

    def draw(self, screen, offset):
        screen.blit(self.background, offset)


class TowerEntrance(TowerRoom):
    def __init__(self, ui):
        super().__init__(
            ui,
            room_number=1,
            door_sides=tuple(TOWER_LAYOUTS[1][1]),
            floor_number=1,
        )
        self.exit = pygame.Rect(self.width//2-35,self.height-95,70,76)
        Village.draw_gate(self.background,self.exit)
        label(self.background,ui.hint_font,"마을로",(self.exit.centerx,self.exit.top-18),CREAM)


ITEMS = (
    ("체력 물약", "붉은색 회복 물약", "#c85753"),
    ("마나 물약", "푸른색 마나 물약", "#557dc4"),
    ("검", "전사가 사용하는 검", "#bfcbd3"),
    ("지팡이", "마법사가 사용하는 지팡이", "#ab80c8"),
    ("활", "궁수가 사용하는 활", "#ad7543"),
    ("화살", "활에 사용하는 화살", "#b29156"),
    ("체력 갑옷", "최대 HP +10 · 완전 회복 · 사망 시 소멸", "#81a8c4"),
    ("공격력 강화검", "보유 1개당 모든 무기 공격력 +10 · 사망 시 소멸", "#efcf79"),
)
PRICES = (10, 10, 50, 50, 50, 5, 50, 40)
JOB_STOCK = {"전사": (2,), "마법사": (3,), "궁수": (4, 5)}


def item_icon(surface, index, x, y, color):
    if index < 2:
        pygame.draw.circle(surface, INK, (x,y+3), 12)
        pygame.draw.circle(surface, color, (x,y+3), 10)
        pygame.draw.rect(surface, "#d4ab74", (x-4,y-13,8,8))
        pygame.draw.circle(surface, CREAM, (x-3,y), 2)
    elif index in (2, 7):
        pygame.draw.polygon(surface,color,[(x-7,y+8),(x+8,y-14),(x+12,y-15),(x+11,y-9),(x-4,y+10)])
        pygame.draw.line(surface,INK,(x-10,y+6),(x-1,y+12),3)
    elif index == 3:
        pygame.draw.line(surface,"#835839",(x-7,y+14),(x+6,y-9),4)
        pygame.draw.circle(surface,color,(x+7,y-10),6)
    elif index == 4:
        pygame.draw.lines(surface,color,False,[(x-6,y-15),(x+6,y-6),(x+9,y+2),(x-6,y+15)],4)
        pygame.draw.line(surface,INK,(x-6,y-15),(x-6,y+15))
    elif index == 6:
        pygame.draw.polygon(surface, color, [(x-8,y-14),(x-17,y-7),(x-12,y+1),
                                            (x-9,y-2),(x-9,y+14),(x+9,y+14),
                                            (x+9,y-2),(x+12,y+1),(x+17,y-7),(x+8,y-14),
                                            (x+4,y-9),(x-4,y-9)])
        pygame.draw.line(surface, "#d8e8ed", (x,y-6), (x,y+11), 2)
    else:
        pygame.draw.line(surface,color,(x-12,y+12),(x+9,y-9),3)
        pygame.draw.polygon(surface,INK,[(x+13,y-14),(x+9,y-3),(x+3,y-9)])


class Shop:
    def __init__(self, ui, player):
        self.ui = ui
        self.player = player
        self.page = 1
        self.cart = Counter()
        self.in_cart = False
        self.cart_index = 0
        self.notice = ""
        self.selected = 0
        self.image = None
        self.fonts = {}
        self.art = {name: load_shop_art(name, size) for name, size in (
            ("interior", (960,540)), ("owner", (136,220)), ("counter", (370,86)),
            ("panel", (572,301)), ("slot", (84,86)), ("slot_selected", (84,86)))}
        self.icons = [load_shop_art(name, (32,32)) for name in
                      ("health_potion","mana_potion","sword","staff","bow","arrow")]
        self.icons.extend((None, None))

    def draw_item(self, art, i, x, y):
        icon = self.icons[i]
        if icon is None:
            item_icon(art,i,x,y,ITEMS[i][2])
        else:
            art.blit(icon,icon.get_rect(center=(x,y)))

    def place_art(self, surface, name, rect):
        image = self.art[name]
        if image is None:
            return False
        surface.blit(image, image.get_rect(center=pygame.Rect(rect).center))
        return True

    @property
    def stock(self):
        return (0, 1, 6, 7) if self.page == 1 else JOB_STOCK[self.player.job]

    def handle_key(self, key):
        """Return True when the player leaves the shop."""
        self.image = None
        self.notice = ""
        if self.in_cart:
            rows = list(self.cart)
            if key == pygame.K_ESCAPE:
                self.in_cart = False
            elif key in (pygame.K_UP, pygame.K_DOWN) and rows:
                self.cart_index = (self.cart_index + (1 if key == pygame.K_DOWN else -1)) % len(rows)
            elif key == pygame.K_BACKSPACE and rows:
                item = rows[self.cart_index]
                self.cart[item] -= 1
                if not self.cart[item]:
                    del self.cart[item]
                self.cart_index = min(self.cart_index, max(0, len(self.cart)-1))
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                cost = self.total()
                if not rows:
                    self.notice = "장바구니가 비어 있습니다"
                elif self.player.gold < cost:
                    self.notice = f"골드가 {cost - self.player.gold}G 부족합니다"
                else:
                    for item, count in self.cart.items():
                        self.player.inventory[ITEMS[item][0]] += count
                    if self.cart[6] > 0:
                        self.player.health = self.player.max_health
                    self.player.gold -= cost
                    self.cart.clear()
                    self.cart_index = 0
                    self.notice = "구매 완료 · 인벤토리에 담았습니다"
            return False
        if key == pygame.K_ESCAPE:
            return True
        if key in (pygame.K_1, pygame.K_2):
            self.page = 1 if key == pygame.K_1 else 2
            self.selected = 0
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.selected = (self.selected + (1 if key == pygame.K_RIGHT else -1)) % len(self.stock)
        elif key == pygame.K_f:
            item = self.stock[self.selected]
            self.cart[item] += 1
            self.notice = f"{ITEMS[item][0]} 1개를 담았습니다"
        elif key == pygame.K_b:
            self.in_cart = True
        return False

    def total(self):
        return sum(PRICES[item] * count for item, count in self.cart.items())

    def draw(self, screen):
        area = pygame.Rect(0,0,960,540).fit(screen.get_rect())
        if self.image is None or self.image.get_size() != area.size:
            art = pygame.Surface((960, 540))
            art.fill("#416a59")
            if not self.place_art(art,"interior",art.get_rect()):
                for y in (118, 180, 242):
                    pygame.draw.rect(art,"#684739",(38,y,324,9))
                    pygame.draw.rect(art,"#c49868",(38,y,324,3))
            for i, item in enumerate(self.stock):
                self.draw_item(art,item,92+(i%2)*84,100+(i//2)*62)
            # 카운터 뒤의 상점 주인
            if not self.place_art(art,"owner",(73,291,136,220)):
                pygame.draw.ellipse(art,"#273e39",(73,352,135,159))
                pygame.draw.rect(art,"#c38e62",(106,379,67,81),border_radius=10)
                pygame.draw.circle(art,"#cf946d",(140,331),38)
                pygame.draw.arc(art,"#503831",(102,291,77,61),0,3.15,13)
                for x in (127,151):
                    pygame.draw.circle(art,INK,(x,331),3)
            if not self.place_art(art,"counter",(0,454,370,86)):
                pygame.draw.rect(art,"#76513e",(0,454,370,86))
                pygame.draw.rect(art,"#bc9567",(0,454,370,9))
            if not self.place_art(art,"panel",(373,18,572,301)):
                pygame.draw.rect(art,"#e8c77c",(373,18,572,301),border_radius=8)
            for i, item in enumerate(() if self.in_cart else self.stock):
                slot = pygame.Rect(389+i*91,77,84,86)
                if not (i == self.selected and self.place_art(art,"slot_selected",slot)):
                    if not self.place_art(art,"slot",slot):
                        pygame.draw.rect(art,"#fff0c8",slot,border_radius=5)
                    pygame.draw.rect(art,"#315b79" if i == self.selected else "#9d7845",
                                     slot,4 if i == self.selected else 2,border_radius=5)
                self.draw_item(art,item,slot.centerx,slot.y+26)
            self.image = pygame.transform.scale(art,area.size)
            self.draw_labels()
        screen.fill(INK)
        screen.blit(self.image,self.image.get_rect(center=screen.get_rect().center))

    def draw_labels(self):
        sx = self.image.get_width() / 960
        sy = self.image.get_height() / 540
        def text(value, x, y, size, color=INK, centered=True):
            px = max(1,round(size * sy))
            if px not in self.fonts:
                self.fonts[px] = pygame.font.Font(str(self.ui.font_path),px)
            rendered = self.fonts[px].render(value,True,color)
            pos = (round(x*sx),round(y*sy))
            self.image.blit(rendered,rendered.get_rect(center=pos) if centered else pos)

        text("상점 주인",141,494,28,CREAM)
        text(f"보유 {self.player.gold}G",795,45,19)
        if self.in_cart:
            text("장바구니",465,45,25)
            if not self.cart:
                text("담긴 물품이 없습니다",402,95,22,centered=False)
            for row,(item,count) in enumerate(self.cart.items()):
                marker = "▶" if row == self.cart_index else "  "
                text(f"{marker}  {ITEMS[item][0]} × {count}",398,78+row*23,18,centered=False)
                text(f"{PRICES[item]*count}G",841,87+row*23,18)
            text(f"합계  {self.total()}G",402,216,23,centered=False)
            help_line = "↑↓ 선택   Backspace 1개 빼기   Enter 구매   Esc 돌아가기"
        else:
            text("1 물약 · 강화" if self.page == 1 else f"2 무기 · {self.player.job}",396,29,25,centered=False)
            for i,item in enumerate(self.stock):
                text(ITEMS[item][0],431+i*91,139,17)
            item = self.stock[self.selected]
            name,description,_ = ITEMS[item]
            text(f"{name}   {PRICES[item]}G",393,178,24,centered=False)
            text(description,393,219,18,centered=False)
            help_line = f"1 물약·강화  2 무기   ←→ 선택   F 담기   B 바구니({sum(self.cart.values())})   Esc 나가기"
        if self.notice:
            text(self.notice,401,266,18,centered=False)
        text(help_line,666,485,16,CREAM)


class Hospital:
    """목조 의원의 간단한 치료 화면."""
    def __init__(self, ui, player):
        self.ui = ui
        self.player = player
        self.image = None
        self.font = pygame.font.Font(str(ui.font_path), 24)
        self.small = pygame.font.Font(str(ui.font_path), 18)
        self.interior = load_hospital_art("interior", (960, 540))
        self.healer = load_hospital_art("healer", (176, 196))
        self.selected = 0
        self.message = ""

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            return True
        if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
            self.selected = 1 - self.selected
            self.message = ""
            return False
        if key in (pygame.K_f, pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.player.health >= self.player.max_health:
                self.message = "이미 건강합니다"
            elif self.player.gold < (50, 100)[self.selected]:
                self.message = f"골드가 {(50, 100)[self.selected] - self.player.gold}G 부족합니다"
            else:
                cost = (50, 100)[self.selected]
                amount = self.player.max_health * (0.5 if self.selected == 0 else 1)
                self.player.gold -= cost
                self.player.health = min(self.player.max_health, self.player.health + amount)
                self.message = f"치료 완료 · 체력 {self.player.health:g} / {self.player.max_health:g} · {cost}G"
        return False

    def draw(self, screen):
        art = pygame.Surface((960, 540))
        if self.interior:
            art.blit(self.interior, (0, 0))
        else:
            art.fill("#73533b")
            for y in range(0, 540, 32):
                pygame.draw.rect(art, "#8f6947", (0, y, 960, 28))
                pygame.draw.line(art, "#523c2b", (0, y+29), (960, y+29), 3)
        if self.healer:
            art.blit(self.healer, (62, 272))
        panel = pygame.Rect(270, 55, 640, 355)
        pygame.draw.rect(art, "#382a21", panel.inflate(10, 10))
        pygame.draw.rect(art, "#d6b77a", panel)
        pygame.draw.rect(art, "#765137", panel, 8)
        def write(s, xy, color="#35291f", font=None):
            art.blit((font or self.font).render(s, True, color), xy)
        write("마을 의원", (310, 82), "#fff0ca")
        write(f"보유 골드  {self.player.gold}G", (685, 88), "#493322", self.small)
        write("약초와 붕대로 상처를 돌봅니다.", (310, 145), font=self.small)
        write(f"체력   {self.player.health:g} / {self.player.max_health:g}", (310, 192))
        options = (("절반 회복", "50G"), ("완전 회복", "100G"))
        for i, (name, price) in enumerate(options):
            box = pygame.Rect(305 + i*276, 250, 250, 76)
            pygame.draw.rect(art, "#88603d" if i == self.selected else "#b49360", box)
            pygame.draw.rect(art, "#f1d99f" if i == self.selected else "#765137", box, 4)
            write(name, (box.x+16, box.y+9), "#fff0ca" if i == self.selected else "#35291f", self.small)
            write(price, (box.x+16, box.y+39), "#fff0ca" if i == self.selected else "#35291f")
        write(self.message, (310, 350), "#7d392e", self.small)
        write("←→ 선택   F / Enter: 치료   Esc: 나가기", (310, 465), "#fff0ca", self.small)
        screen.blit(pygame.transform.scale(art, screen.get_size()), (0, 0))
