from machine import Pin, SoftI2C
import ssd1306
import time
import math
try:
    import urandom as random
except ImportError:
    import random

# OLED on ESP32-C3 SuperMini: SDA = GPIO5, SCL = GPIO6
i2c = SoftI2C(scl=Pin(6), sda=Pin(5))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Built-in BOOT button = GPIO9 (reads 0 while pressed)
button = Pin(9, Pin.IN, Pin.PULL_UP)

R = 18                         # normal eye radius
LEFT_CX, RIGHT_CX, CY = 36, 92, 38
PUPIL_R = 10
LASH_LEN = 6
LASH_ANGLES = (20, 30, 50, 70)     # degrees from the outer side, going up
cur_x, cur_y = 0, 0            # where the pupils look (normal mood)
MOODS = ("normal", "normal", "happy", "sleepy", "surprised", "angry")


def draw_lashes(cx, cy, xr, yr, side):
    # side = -1 for the left eye (lashes sweep left), +1 for the right eye
    for deg in LASH_ANGLES:
        a = math.radians(deg)
        dx = math.cos(a) * side
        dy = -math.sin(a)
        oled.line(cx + int(xr * dx), cy + int(yr * dy),
                  cx + int((xr + LASH_LEN) * dx), cy + int((yr + LASH_LEN) * dy), 1)


def draw_eye(cx, side, openness=1.0, r=R, pr=PUPIL_R, px=0, py=0, spark=2):
    yr = max(1, int(r * openness))
    oled.ellipse(cx, CY, r, yr, 1, True)                 # white round eye
    if yr > 10:
        x, y = cx + px, CY + py
        oled.ellipse(x, y, pr, pr, 0, True)              # black pupil
        off = max(1, pr * 3 // 8)
        oled.ellipse(x - off, y - off, spark, spark, 1, True)   # sparkle
    draw_lashes(cx, CY, r, yr, side)


def draw_face(openness):                                  # normal mood
    oled.fill(0)
    draw_eye(LEFT_CX, -1, openness, R, PUPIL_R, cur_x, cur_y)
    draw_eye(RIGHT_CX, 1, openness, R, PUPIL_R, cur_x, cur_y)
    oled.show()


def draw_sleepy():                                        # half-closed eyes + zz
    oled.fill(0)
    for cx, side in ((LEFT_CX, -1), (RIGHT_CX, 1)):
        oled.ellipse(cx, CY, R, R, 1, True)
        oled.ellipse(cx, CY + 6, 6, 6, 0, True)
        oled.fill_rect(cx - R - 1, CY - R - 1, 2 * R + 3, R + 1, 0)   # heavy eyelid
        draw_lashes(cx, CY, R, 2, side)
    oled.text("z", 112, 4, 1)
    oled.text("z", 104, 14, 1)
    oled.show()


def draw_surprised():                                     # big eyes, tiny pupils
    oled.fill(0)
    draw_eye(LEFT_CX, -1, 1.0, 22, 4, 0, 0, 1)
    draw_eye(RIGHT_CX, 1, 1.0, 22, 4, 0, 0, 1)
    oled.show()


def draw_angry():                                         # slanted eyebrows
    oled.fill(0)
    for cx, side in ((LEFT_CX, -1), (RIGHT_CX, 1)):
        draw_eye(cx, side, 1.0, R, 6, 0, 2, 2)
        top = CY - R - 2
        for y in range(top, CY - 1):
            t = (y - top) * (2 * R + 4) // R
            if side < 0:                                  # inner side is on the right
                xb = cx - R - 2 + t
                oled.hline(xb, y, (cx + R + 2) - xb + 1, 0)
            else:                                         # inner side is on the left
                xe = cx + R + 2 - t
                oled.hline(cx - R - 2, y, xe - (cx - R - 2) + 1, 0)
        draw_lashes(cx, CY, R, R, side)
    oled.show()


# ---------- cute extras: blush, mouth, sparkles, sprinkles, floating hearts ----------
BLUSH = []                                    # dithered ellipse under each eye
for bx in (LEFT_CX, RIGHT_CX):
    for dy in range(-3, 4):
        for dx in range(-10, 11):
            if 9 * dx * dx + 100 * dy * dy <= 900 and (dx + dy) % 2 == 0:
                BLUSH.append((bx + dx, CY + 21 + dy))

SPARKLES = ((8, 10), (40, 6), (88, 8), (120, 14), (6, 42), (122, 44))
TWINKLE = (0, 1, 2, 3, 2, 1)                  # sparkle size over time
BOB = (0, -1, -2, -1)                         # happy hop
SX = [0] * 8                                  # sprinkle positions
SY = [0] * 8
HX = [0] * 4                                  # floating mini-hearts
HY = [0] * 4


def px(x, y):
    if 0 <= x < 128 and 0 <= y < 64:
        oled.pixel(x, y, 1)


def reset_particles():
    for i in range(8):
        SX[i] = random.getrandbits(7)
        SY[i] = random.getrandbits(6)
    for i in range(4):
        HX[i] = 4 + random.getrandbits(7) % 116
        HY[i] = 14 * i + random.getrandbits(3) + 8


def draw_blush():
    for x, y in BLUSH:
        oled.pixel(x, y, 1)


def draw_mouth():                             # tiny cat mouth between the eyes
    oled.line(60, CY + 9, 62, CY + 12, 1)
    oled.line(62, CY + 12, 64, CY + 9, 1)
    oled.line(64, CY + 9, 66, CY + 12, 1)
    oled.line(66, CY + 12, 68, CY + 9, 1)


def draw_sparkle(x, y, s):
    px(x, y)
    for i in range(1, s + 1):
        px(x - i, y)
        px(x + i, y)
        px(x, y - i)
        px(x, y + i)


def draw_sparkles(f):
    for k in range(len(SPARKLES)):
        x, y = SPARKLES[k]
        draw_sparkle(x, y, TWINKLE[(f + 2 * k) % 6])


def draw_sprinkles():                         # confetti falling down
    for i in range(8):
        SY[i] += 2 + i % 2
        if SY[i] > 63:
            SY[i] = 0
            SX[i] = random.getrandbits(7)
        if i % 3 == 0:
            draw_sparkle(SX[i], SY[i], 1)
        else:
            oled.fill_rect(SX[i], SY[i], 2, 2, 1)


def draw_mini_heart(x, y):
    px(x + 1, y)
    px(x + 3, y)
    for i in range(5):
        px(x + i, y + 1)
        px(x + i, y + 2)
    for i in range(3):
        px(x + 1 + i, y + 3)
    px(x + 2, y + 4)


def draw_float_hearts():                      # mini hearts drifting up
    for i in range(4):
        HY[i] -= 2
        if HY[i] < -5:
            HY[i] = 63
            HX[i] = 4 + random.getrandbits(7) % 116
        draw_mini_heart(HX[i], HY[i])


def draw_happy_frame(f):                      # ^ ^ eyes, blush, mouth, sparkles, sprinkles
    oled.fill(0)
    oy = BOB[(f // 2) % 4]
    for cx in (LEFT_CX, RIGHT_CX):
        for t in range(5):
            oled.line(cx - 14, CY + 8 + t + oy, cx, CY - 6 + t + oy, 1)
            oled.line(cx, CY - 6 + t + oy, cx + 14, CY + 8 + t + oy, 1)
    draw_blush()
    draw_mouth()
    draw_sparkles(f)
    draw_sprinkles()
    oled.show()


def draw_hearts_frame(f):                     # heart eyes, blush, floating hearts
    oled.fill(0)
    oy = -1 if (f // 2) % 2 else 0
    draw_heart(LEFT_CX, CY + oy)
    draw_heart(RIGHT_CX, CY + oy)
    draw_blush()
    draw_sparkles(f)
    draw_float_hearts()
    oled.show()


def draw_heart(cx, cy):
    oled.ellipse(cx - 6, cy - 3, 7, 7, 1, True)           # left bump
    oled.ellipse(cx + 6, cy - 3, 7, 7, 1, True)           # right bump
    for i in range(13):                                   # pointy bottom
        oled.hline(cx - 12 + i, cy + 2 + i, 25 - 2 * i, 1)


def draw_mood(m):
    if m == "happy":
        reset_particles()
        draw_happy_frame(0)
    elif m == "sleepy":
        draw_sleepy()
    elif m == "surprised":
        draw_surprised()
    elif m == "angry":
        draw_angry()
    else:
        draw_face(1.0)


def blink():
    for o in (0.7, 0.4, 0.1, 0.4, 0.7, 1.0):
        draw_face(o)
        time.sleep_ms(30)


def look_to(tx, ty, steps=6):
    global cur_x, cur_y
    sx, sy = cur_x, cur_y
    for i in range(1, steps + 1):
        cur_x = sx + (tx - sx) * i // steps
        cur_y = sy + (ty - sy) * i // steps
        draw_face(1.0)
        time.sleep_ms(25)


def next_idle():
    return time.ticks_add(time.ticks_ms(), random.getrandbits(11) + 1000)   # 1 to 3 s


def next_mood():
    return time.ticks_add(time.ticks_ms(), random.getrandbits(12) + 6000)   # 6 to 10 s


# ---- main loop ----
mood = "normal"
reset_particles()
draw_face(1.0)
idle_t = next_idle()
mood_t = next_mood()
anim_t = time.ticks_ms()
f = 0
while True:
    if button.value() == 0:                    # button held: heart eyes with floating hearts!
        reset_particles()
        hf = 0
        while button.value() == 0:
            draw_hearts_frame(hf)
            hf += 1
            time.sleep_ms(80)
        draw_mood(mood)
        idle_t = next_idle()
        mood_t = next_mood()
    else:
        now = time.ticks_ms()
        if time.ticks_diff(now, mood_t) >= 0:  # time for a new mood
            new = MOODS[random.getrandbits(3) % len(MOODS)]
            if new != mood:
                cur_x, cur_y = 0, 0
                blink()                         # quick blink between moods
                mood = new
                f = 0
                draw_mood(mood)
            mood_t = next_mood()
            idle_t = next_idle()
        elif mood == "happy":
            if time.ticks_diff(now, anim_t) >= 0:
                f += 1
                draw_happy_frame(f)
                anim_t = time.ticks_add(now, 90)
        elif mood == "normal" and time.ticks_diff(now, idle_t) >= 0:
            c = random.getrandbits(2)
            if c == 0:
                blink()
            elif c == 1:
                look_to(-7, 0)
            elif c == 2:
                look_to(7, 0)
            else:
                look_to(0, 0)
            idle_t = next_idle()
    time.sleep_ms(10)

