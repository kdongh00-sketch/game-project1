import pygame


class Slime:
    max_health = 180
    attack_damage = 5
    speed = 127.5
    shot_interval = 1.5 / 0.7
    attack_range = 480

    def __init__(self, center, ranged=False, speed_multiplier=1):
        self.rect = pygame.Rect(0, 0, 48, 34)
        self.rect.center = center
        self.position = pygame.Vector2(center)
        self.max_health = 120 if ranged else 180
        self.health = self.max_health
        self.speed = type(self).speed * speed_multiplier
        self.flash = 0
        self.ranged = ranged
        self.shot_cooldown = self.shot_interval

    def update(self, dt, player, walls):
        self.flash = max(0, self.flash - dt)
        direction = pygame.Vector2(player.rect.center) - self.position
        distance = direction.length()
        move = distance > 2 and not self.rect.colliderect(player.rect)
        if self.ranged:
            self.shot_cooldown = max(0, self.shot_cooldown - dt)
            move = distance > 300 or 2 < distance < 220
            if distance < 220:
                direction = -direction
        if move:
            movement = direction.normalize() * self.speed * dt
            for axis in ("x", "y"):
                old = getattr(self.position, axis)
                setattr(self.position, axis, old + getattr(movement, axis))
                self.rect.center = self.position
                if any(self.rect.colliderect(wall) for wall in walls):
                    setattr(self.position, axis, old)
                    self.rect.center = self.position

    def draw(self, screen, offset):
        rect = self.rect.move(offset)
        pygame.draw.ellipse(screen, "#c4ffb4" if self.flash else "#54bd51", rect)
        pygame.draw.ellipse(screen, "#267c37", rect, 2)
        if self.ranged:
            pygame.draw.ellipse(screen, "#e1f59a", rect.inflate(-18, -16), 2)
        for x in (rect.centerx - 8, rect.centerx + 8):
            pygame.draw.circle(screen, "#182d21", (x, rect.centery - 2), 3)
        bar = pygame.Rect(rect.left, rect.top - 10, rect.width, 5)
        pygame.draw.rect(screen, "#402b32", bar)
        pygame.draw.rect(screen, "#7aee70", (bar.x, bar.y, round(bar.w * self.health / self.max_health), bar.h))


class SlimeShot:
    def __init__(self, center, target, damage):
        self.position = pygame.Vector2(center)
        direction = pygame.Vector2(target) - self.position
        self.velocity = direction.normalize() * 260 if direction.length_squared() else pygame.Vector2(260, 0)
        self.damage = damage
        self.age = 0

    def advance(self, dt, room, player):
        previous = self.position.copy()
        self.position += self.velocity * dt
        self.age += dt
        if (self.age > Slime.attack_range / 260 or not room.background.get_rect().collidepoint(self.position)
                or any(wall.inflate(12, 12).clipline(previous, self.position) for wall in room.walls)):
            return "expired"
        if player.rect.inflate(12, 12).clipline(previous, self.position):
            return "hit"
        return "moving"

    def draw(self, screen, offset):
        center = self.position + offset
        pygame.draw.circle(screen, "#244d22", center, 7)
        pygame.draw.circle(screen, "#b4ee62", center, 5)


class TowerCombat:
    def __init__(self):
        self.rooms = {}
        self.hurt_cooldown = 0
        self.shots = []
        self.active_room = None
        self.rewarded_rooms = set()

    def enemies(self, room):
        if room.floor_number != 1:
            return []
        key = room.room_number
        if key not in self.rooms:
            # Keep spawns away from door arrivals and central floor portals.
            self.rooms[key] = [Slime((round(room.width * x), round(room.height * y)),
                                    ranged=i >= 3, speed_multiplier=(1.2, .8, 1, 1, .8)[i])
                               for i, (x, y) in enumerate(
                                   ((.3, .35), (.7, .35), (.5, .7), (.3, .65), (.7, .65)))]
        return self.rooms[key]

    def is_locked(self, room):
        return bool(self.enemies(room))

    def update(self, dt, room, player, attack, stand):
        self.hurt_cooldown = max(0, self.hurt_cooldown - dt)
        key = (room.floor_number, room.room_number)
        if key != self.active_room:
            self.shots.clear()
            self.active_room = key
        enemies = self.enemies(room)
        for slime in enemies[:]:
            slime.update(dt, player, room.walls)
            if attack is not None and slime not in attack.hit_targets:
                hit = (attack.sword_hits(player, stand, slime.rect) if attack.weapon == "검"
                       else bool(slime.rect.inflate(12, 12).clipline(
                           attack.previous_position, attack.position)))
                if hit:
                    attack.hit_targets.add(slime)
                    slime.health = max(0, slime.health - player.basic_attack_damage)
                    slime.flash = .15
                    if attack.weapon != "검":
                        attack = None
            if slime.health <= 0:
                enemies.remove(slime)
                continue
            if slime.ranged and slime.shot_cooldown == 0:
                if (pygame.Vector2(player.rect.center) - slime.position).length() <= slime.attack_range:
                    self.shots.append(SlimeShot(slime.rect.center, player.rect.center, slime.attack_damage))
                    slime.shot_cooldown = slime.shot_interval
            if not slime.ranged and self.hurt_cooldown == 0 and slime.rect.colliderect(player.rect):
                player.take_damage(slime.attack_damage)
                self.hurt_cooldown = .8
                if player.health <= 0:
                    return None
        if room.floor_number == 1 and not enemies:
            if key not in self.rewarded_rooms:
                player.gold += 30
                self.rewarded_rooms.add(key)
            self.shots.clear()
        for shot in self.shots[:]:
            result = shot.advance(dt, room, player)
            if result != "moving":
                self.shots.remove(shot)
            if result == "hit" and self.hurt_cooldown == 0:
                player.take_damage(shot.damage)
                self.hurt_cooldown = .8
                if player.health <= 0:
                    return None
        return attack

    def draw(self, screen, offset, room):
        for slime in self.enemies(room):
            slime.draw(screen, offset)
        if self.active_room == (room.floor_number, room.room_number):
            for shot in self.shots:
                shot.draw(screen, offset)
