# =========================================
# GLOBAL LOST & FOUND APP
# PROFILES + CHATS + FORUM POSTS VERSION
# =========================================

import hashlib
import math
import os
import secrets
import sqlite3
import tkinter as tk
from tkinter import filedialog

import pygame

pygame.init()
pygame.key.set_repeat(350, 35)

WIDTH, HEIGHT = 1250, 820
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Lost & Found")
clock = pygame.time.Clock()

# =========================================
# COLORS + FONTS
# =========================================

BG = (15, 17, 29)
PANEL = (31, 36, 58)
PANEL_2 = (38, 45, 72)
INPUT = (48, 56, 84)
MODAL = (38, 43, 68)
OVERLAY = (0, 0, 0, 155)

ACCENT = (76, 148, 255)
ACCENT_HOVER = (105, 175, 255)
SECONDARY = (155, 98, 255)
SECONDARY_HOVER = (183, 130, 255)
TEAL = (69, 208, 190)
GOLD = (247, 194, 76)
SILVER = (194, 209, 229)
BRONZE = (222, 148, 82)
YES = (62, 176, 112)
YES_HOVER = (85, 202, 138)
NO = (190, 82, 92)
NO_HOVER = (215, 104, 112)

TEXT = (246, 247, 252)
SUBTEXT = (177, 184, 205)
ERROR = (255, 135, 145)
SUCCESS = (132, 232, 172)
BORDER = (98, 113, 158)
BLACK = (0, 0, 0)

title_font = pygame.font.SysFont("arial", 42, bold=True)
big_font = pygame.font.SysFont("arial", 32, bold=True)
font = pygame.font.SysFont("arial", 24)
small_font = pygame.font.SysFont("arial", 18)

# =========================================
# APP STORAGE
# =========================================

APP_DATA_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "LostAndFound"
)
IMAGE_DIR = os.path.join(APP_DATA_DIR, "images")

os.makedirs(IMAGE_DIR, exist_ok=True)

# =========================================
# DATABASE
# =========================================

conn = sqlite3.connect(os.path.join(APP_DATA_DIR, "lost_found.db"))
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    helped_count INTEGER DEFAULT 0,
    password_salt TEXT,
    birthday TEXT DEFAULT '',
    gender TEXT DEFAULT '',
    profile_image TEXT DEFAULT '',
    display_personal_details INTEGER DEFAULT 1
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    description TEXT,
    location TEXT,
    image_path TEXT,
    user_id INTEGER,
    post_type TEXT DEFAULT 'lost_item',
    category TEXT DEFAULT 'General',
    is_urgent INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookmarks (
    user_id INTEGER,
    item_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, item_id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER,
    owner_id INTEGER,
    requester_id INTEGER,
    is_forum INTEGER DEFAULT 0,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(item_id, owner_id, requester_id, is_forum)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER,
    sender_id INTEGER,
    body TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS app_state (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")


def add_column_if_missing(table, column, definition):
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    if column not in columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


add_column_if_missing("users", "helped_count", "INTEGER DEFAULT 0")
add_column_if_missing("users", "password_salt", "TEXT")
add_column_if_missing("users", "birthday", "TEXT DEFAULT ''")
add_column_if_missing("users", "gender", "TEXT DEFAULT ''")
add_column_if_missing("users", "profile_image", "TEXT DEFAULT ''")
add_column_if_missing("users", "display_personal_details", "INTEGER DEFAULT 1")
add_column_if_missing("items", "user_id", "INTEGER")
add_column_if_missing("items", "post_type", "TEXT DEFAULT 'lost_item'")
add_column_if_missing("items", "category", "TEXT DEFAULT 'General'")
add_column_if_missing("items", "is_urgent", "INTEGER DEFAULT 0")
conn.commit()

os.makedirs(IMAGE_DIR, exist_ok=True)

# =========================================
# HELPERS
# =========================================

def secure_hash(password, salt):
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120000
    )
    return hashed.hex()


def make_password(password):
    salt = secrets.token_hex(16)
    return secure_hash(password, salt), salt


def old_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password, saved_hash, salt):
    if salt:
        return secrets.compare_digest(secure_hash(password, salt), saved_hash)
    return secrets.compare_digest(old_hash(password), saved_hash)


def draw_text(surface, text, text_font, color, pos):
    surface.blit(text_font.render(text, True, color), pos)


def draw_centered_text(surface, text, text_font, color, center):
    rendered = text_font.render(text, True, color)
    surface.blit(rendered, rendered.get_rect(center=center))


def set_centered_button_row(buttons, center_x, y, widths, height=58, gap=34):
    total_width = sum(widths) + gap * (len(buttons) - 1)
    x = center_x - total_width // 2
    for button, width in zip(buttons, widths):
        button.rect = pygame.Rect(x, y, width, height)
        x += width + gap


def draw_toggle(surface, rect, is_on):
    color = YES if is_on else NO
    knob_radius = rect.height // 2 - 5
    knob_x = rect.right - rect.height // 2 if is_on else rect.x + rect.height // 2

    pygame.draw.rect(surface, color, rect, border_radius=rect.height // 2)
    pygame.draw.circle(surface, TEXT, (knob_x, rect.centery), knob_radius)

    label = "On" if is_on else "Off"
    label_surface = small_font.render(label, True, TEXT)
    label_x = rect.x - label_surface.get_width() - 14
    surface.blit(label_surface, (label_x, rect.y + 12))


def draw_leaderboard_particles(surface, ticks):
    sparkle_colors = [GOLD, TEAL, SECONDARY, SILVER]

    for index in range(34):
        base_x = 90 + (index * 137) % 1080
        base_y = 145 + (index * 83) % 360
        drift = math.sin(ticks / 650 + index * 0.9)
        bob = math.cos(ticks / 520 + index * 0.7)
        x = int(base_x + drift * 18)
        y = int(base_y + bob * 12)
        radius = 2 + (index % 3)
        pygame.draw.circle(surface, sparkle_colors[index % len(sparkle_colors)], (x, y), radius)


def draw_first_place_orbit(surface, rect, ticks):
    center = rect.center
    orbit_x = rect.width // 2 + 22
    orbit_y = rect.height // 2 + 18

    for index in range(10):
        angle = ticks / 560 + index * (math.tau / 10)
        x = int(center[0] + math.cos(angle) * orbit_x)
        y = int(center[1] + math.sin(angle) * orbit_y)
        radius = 3 + (index % 2)
        color = GOLD if index % 2 == 0 else TEAL
        pygame.draw.circle(surface, color, (x, y), radius)

    for ring in range(3):
        scale = 1 + ring * 16 + int((math.sin(ticks / 420 + ring) + 1) * 5)
        glow_rect = rect.inflate(scale, scale)
        pygame.draw.rect(surface, GOLD, glow_rect, 2, border_radius=20)


def draw_profile_avatar(surface, username, image_path, center, size, ring_color):
    rect = pygame.Rect(0, 0, size, size)
    rect.center = center

    pygame.draw.circle(surface, ring_color, center, size // 2 + 4)

    if image_path and os.path.exists(image_path):
        try:
            img = pygame.image.load(image_path)
            img = pygame.transform.scale(img, (size, size))
            surface.blit(img, rect)
            pygame.draw.rect(surface, ring_color, rect, 2, border_radius=8)
            return
        except pygame.error:
            pass

    pygame.draw.rect(surface, SECONDARY, rect, border_radius=8)
    initial = (username or "?")[:1].upper()
    draw_centered_text(surface, initial, font, TEXT, center)


def draw_soft_background(surface):
    surface.fill(BG)
    pygame.draw.circle(surface, (35, 55, 98), (90, 90), 135)
    pygame.draw.circle(surface, (73, 47, 112), (1145, 80), 155)
    pygame.draw.circle(surface, (25, 91, 93), (1090, 760), 135)
    pygame.draw.circle(surface, (73, 63, 32), (110, 730), 115)


def image_picker():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askopenfilename(
        title="Choose an image",
        filetypes=[
            ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif"),
            ("All files", "*.*")
        ]
    )
    root.destroy()
    return path


def set_state(key, value):
    cursor.execute(
        "INSERT OR REPLACE INTO app_state (key, value) VALUES (?, ?)",
        (key, str(value))
    )
    conn.commit()


def get_state(key):
    cursor.execute("SELECT value FROM app_state WHERE key=?", (key,))
    row = cursor.fetchone()
    return row[0] if row else ""


def set_message(text, color=SUBTEXT, duration=240):
    global message, message_color, message_timer
    message = text
    message_color = color
    message_timer = duration


def deactivate_auth_controls():
    for box in [signup_username, signup_password, login_username, login_password]:
        box.active = False
        box.cursor_visible = True
        box.cursor_timer = 0

    for dropdown in signup_dropdowns:
        dropdown.open = False


def clear_auth_controls():
    for box in [signup_username, signup_password, login_username, login_password]:
        box.text = ""
        box.active = False
        box.cursor_visible = True
        box.cursor_timer = 0

    for dropdown in signup_dropdowns:
        dropdown.selected = ""
        dropdown.open = False
        dropdown.scroll = 0


def current_user_row():
    if not current_user:
        return None
    cursor.execute("""
    SELECT id, username, helped_count, birthday, gender, profile_image,
           COALESCE(display_personal_details, 1)
    FROM users WHERE id=?
    """, (current_user["id"],))
    return cursor.fetchone()


def load_current_user_from_state():
    saved_id = get_state("current_user_id")
    if not saved_id:
        return None
    cursor.execute("SELECT id, username FROM users WHERE id=?", (saved_id,))
    row = cursor.fetchone()
    if not row:
        set_state("current_user_id", "")
        return None
    return {"id": row[0], "username": row[1]}


# =========================================
# UI CLASSES
# =========================================

class InputBox:
    def __init__(self, x, y, w, h, placeholder="", password=False, limit=240):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = ""
        self.placeholder = placeholder
        self.password = password
        self.limit = limit
        self.active = False
        self.cursor_visible = True
        self.cursor_timer = 0
        self.scroll_offset = 0

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            if self.active:
                self.cursor_visible = True
                self.cursor_timer = 0

        if event.type == pygame.KEYDOWN and self.active:
            if event.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                self.text = self.text[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_TAB):
                return
            elif event.unicode and len(self.text) < self.limit:
                self.text += event.unicode

    def update(self):
        self.cursor_timer += 1
        if self.cursor_timer >= 30:
            self.cursor_visible = not self.cursor_visible
            self.cursor_timer = 0

        shown_text = self.display_text()
        text_width = font.size(shown_text)[0]
        max_width = self.rect.width - 25
        self.scroll_offset = max(0, text_width - max_width)

    def display_text(self):
        if self.password:
            return "*" * len(self.text)
        return self.text

    def draw(self, surface):
        border_color = ACCENT if self.active else BORDER
        pygame.draw.rect(surface, INPUT, self.rect, border_radius=12)
        pygame.draw.rect(surface, border_color, self.rect, 2, border_radius=12)

        old_clip = surface.get_clip()
        clip_rect = pygame.Rect(self.rect.x + 10, self.rect.y, self.rect.width - 20, self.rect.height)
        surface.set_clip(clip_rect.clip(old_clip))

        shown_text = self.display_text()
        if self.text:
            txt_surface = font.render(shown_text, True, TEXT)
            surface.blit(txt_surface, (self.rect.x + 10 - self.scroll_offset, self.rect.y + 12))
        else:
            placeholder = font.render(self.placeholder, True, SUBTEXT)
            surface.blit(placeholder, (self.rect.x + 10, self.rect.y + 12))

        if self.active and self.cursor_visible:
            cursor_x = self.rect.x + 10 + font.size(shown_text)[0] - self.scroll_offset
            pygame.draw.line(
                surface,
                TEXT,
                (cursor_x, self.rect.y + 10),
                (cursor_x, self.rect.y + self.rect.height - 10),
                2
            )

        surface.set_clip(old_clip)


class Button:
    def __init__(self, x, y, w, h, text, color=ACCENT, hover_color=ACCENT_HOVER):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.hover_amount = 0.0

    def draw(self, surface, enabled=True):
        mouse = pygame.mouse.get_pos()
        hover = enabled and self.rect.collidepoint(mouse)
        target = 1.0 if hover else 0.0
        self.hover_amount += (target - self.hover_amount) * 0.12

        color = self.hover_color if hover else self.color
        if not enabled:
            color = BORDER
        draw_rect = self.rect.copy()
        inflate = int(6 * self.hover_amount)
        draw_rect.inflate_ip(inflate, inflate)

        pygame.draw.rect(surface, color, draw_rect, border_radius=14)
        rendered = font.render(self.text, True, TEXT)
        surface.blit(rendered, rendered.get_rect(center=draw_rect.center))

    def clicked(self, event, enabled=True):
        return (
            enabled
            and event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


class Dropdown:
    def __init__(self, x, y, w, h, placeholder, options, max_open=6):
        self.rect = pygame.Rect(x, y, w, h)
        self.placeholder = placeholder
        self.options = options
        self.max_open = max_open
        self.selected = ""
        self.open = False
        self.scroll = 0
        self.visual_scroll = 0.0

    def update(self):
        self.visual_scroll += (self.scroll - self.visual_scroll) * 0.22

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.open = not self.open
                return True

            if self.open:
                option_rects = self.option_rects()
                for index, rect in option_rects:
                    if rect.collidepoint(event.pos):
                        self.selected = self.options[index]
                        self.open = False
                        return True

                self.open = False

        if event.type == pygame.MOUSEWHEEL and self.open:
            max_scroll = max(0, len(self.options) - self.max_open)
            self.scroll = max(0, min(max_scroll, self.scroll - event.y))
            return True

        return False

    def option_rects(self):
        rects = []
        start = max(0, min(len(self.options) - 1, int(self.visual_scroll)))
        offset_pixels = (self.visual_scroll - start) * self.rect.height
        visible = self.options[start:start + self.max_open + 1]
        for offset, _ in enumerate(visible):
            index = start + offset
            rect = pygame.Rect(
                self.rect.x,
                self.rect.bottom + offset * self.rect.height - int(offset_pixels),
                self.rect.width,
                self.rect.height
            )
            rects.append((index, rect))
        return rects

    def draw_closed(self, surface):
        mouse = pygame.mouse.get_pos()
        border_color = ACCENT if self.open or self.rect.collidepoint(mouse) else BORDER
        pygame.draw.rect(surface, INPUT, self.rect, border_radius=12)
        pygame.draw.rect(surface, border_color, self.rect, 2, border_radius=12)

        text = self.selected if self.selected else self.placeholder
        color = TEXT if self.selected else SUBTEXT
        rendered = font.render(text, True, color)
        surface.blit(rendered, (self.rect.x + 12, self.rect.y + 12))

        arrow = small_font.render("v", True, SUBTEXT)
        surface.blit(arrow, (self.rect.right - 24, self.rect.y + 17))

    def draw_open(self, surface):
        if not self.open:
            return

        for index, rect in self.option_rects():
            hover = rect.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(surface, PANEL_2 if hover else INPUT, rect)
            pygame.draw.rect(surface, BORDER, rect, 1)
            rendered = small_font.render(str(self.options[index]), True, TEXT)
            surface.blit(rendered, (rect.x + 10, rect.y + 14))


def update_mouse_cursor():
    mouse = pygame.mouse.get_pos()

    text_boxes = []
    buttons = []
    dropdowns = []

    if confirm_delete_account or pending_delete_item_id is not None:
        buttons = [yes_btn, no_btn]
    elif selected_post is not None:
        buttons = [action_chat_btn, action_save_btn, action_delete_btn, no_btn]
    elif current_view == "signup":
        text_boxes = [signup_username, signup_password]
        buttons = [signup_btn, show_login_btn, leaderboard_btn]
        dropdowns = signup_dropdowns
    elif current_view == "login":
        text_boxes = [login_username, login_password]
        buttons = [login_btn, show_signup_btn, leaderboard_btn]
    elif current_view == "main":
        text_boxes = [post_title, post_desc, post_location, search_input]
        buttons = [
            leaderboard_btn, profile_btn, logout_btn, post_type_btn,
            choose_image_btn, urgent_btn, clear_form_btn, add_post_btn,
            clear_search_btn, my_posts_btn
        ]
        dropdowns = [post_category, filter_category]
    elif current_view == "profile":
        buttons = [back_btn, logout_btn, chats_btn, saved_btn, settings_btn]
    elif current_view == "settings":
        text_boxes = [new_username_input, old_password_input, new_password_input]
        buttons = [
            back_btn, change_username_btn, change_password_btn,
            profile_image_btn, delete_account_btn
        ]
        if personal_details_toggle_rect.collidepoint(mouse):
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
            return
    elif current_view == "leaderboard":
        buttons = [back_btn]
    elif current_view == "chats":
        buttons = [back_btn]
    elif current_view == "saved":
        buttons = [back_btn]
    elif current_view == "chat":
        text_boxes = [chat_input]
        buttons = [back_btn, send_btn]

    if any(box.rect.collidepoint(mouse) for box in text_boxes):
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_IBEAM)
    elif any(button.rect.collidepoint(mouse) for button in buttons):
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
    elif any(dropdown.rect.collidepoint(mouse) for dropdown in dropdowns):
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
    else:
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)


# =========================================
# INPUTS + BUTTONS
# =========================================

signup_username = InputBox(445, 185, 360, 50, "Username")
signup_password = InputBox(445, 250, 360, 50, "Password", password=True)
login_username = InputBox(445, 260, 360, 50, "Username")
login_password = InputBox(445, 325, 360, 50, "Password", password=True)

months = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
days = [str(day) for day in range(1, 32)]
years = [str(year) for year in range(2026, 1900, -1)]
genders = ["Female", "Male", "Non-binary", "Prefer not to say"]

signup_month = Dropdown(445, 315, 135, 50, "Month", months)
signup_day = Dropdown(590, 315, 80, 50, "Day", days)
signup_year = Dropdown(680, 315, 125, 50, "Year", years)
signup_gender = Dropdown(445, 380, 360, 50, "Gender", genders)
signup_dropdowns = [signup_month, signup_day, signup_year, signup_gender]

post_categories = [
    "General", "Electronics", "Keys", "Wallet / ID", "Bags",
    "Clothing", "Books", "Sports", "Jewelry", "Other"
]
post_category = Dropdown(70, 445, 500, 52, "Category", post_categories)
filter_category = Dropdown(690, 292, 225, 46, "All Categories", ["All Categories"] + post_categories, max_open=5)

post_title = InputBox(70, 225, 500, 52, "Post title")
post_desc = InputBox(70, 300, 500, 52, "Description")
post_location = InputBox(70, 375, 500, 52, "Location / Area")
search_input = InputBox(690, 225, 365, 52, "Search posts")

chat_input = InputBox(255, 725, 760, 52, "Write a message", limit=500)
new_username_input = InputBox(445, 225, 360, 50, "New username")
old_password_input = InputBox(445, 330, 360, 50, "Current password", password=True)
new_password_input = InputBox(445, 395, 360, 50, "New password", password=True)

all_inputs = [
    signup_username, signup_password,
    login_username, login_password, post_title, post_desc, post_location,
    search_input, chat_input, new_username_input, old_password_input,
    new_password_input
]

signup_btn = Button(445, 455, 170, 52, "Sign Up", YES, YES_HOVER)
show_login_btn = Button(635, 455, 170, 52, "Log In")
login_btn = Button(445, 395, 170, 52, "Log In", YES, YES_HOVER)
show_signup_btn = Button(635, 395, 170, 52, "Sign Up")

leaderboard_btn = Button(55, 38, 165, 48, "Leaderboard", SECONDARY, SECONDARY_HOVER)
profile_btn = Button(905, 38, 125, 48, "Profile", SECONDARY, SECONDARY_HOVER)
logout_btn = Button(1050, 38, 125, 48, "Log Out", NO, NO_HOVER)
back_btn = Button(55, 38, 120, 48, "Back")
post_type_btn = Button(70, 450, 190, 52, "Lost Item", SECONDARY, SECONDARY_HOVER)
choose_image_btn = Button(280, 450, 170, 52, "Add Image")
add_post_btn = Button(180, 535, 220, 58, "Post")
clear_form_btn = Button(95, 670, 140, 58, "Clear", SECONDARY, SECONDARY_HOVER)
clear_search_btn = Button(1070, 225, 100, 52, "Clear", SECONDARY, SECONDARY_HOVER)
urgent_btn = Button(185, 610, 270, 46, "Urgent: Off", NO, NO_HOVER)
my_posts_btn = Button(930, 292, 145, 46, "All Posts", SECONDARY, SECONDARY_HOVER)

action_chat_btn = Button(475, 445, 130, 58, "Chat", SECONDARY, SECONDARY_HOVER)
action_save_btn = Button(475, 445, 130, 58, "Save", YES, YES_HOVER)
action_delete_btn = Button(645, 445, 130, 58, "Delete", NO, NO_HOVER)
yes_btn = Button(475, 470, 130, 58, "Yes", YES, YES_HOVER)
no_btn = Button(645, 470, 130, 58, "No", NO, NO_HOVER)

chats_btn = Button(95, 630, 145, 54, "Chats")
saved_btn = Button(95, 695, 145, 54, "Saved", YES, YES_HOVER)
settings_btn = Button(260, 695, 145, 54, "Settings", SECONDARY, SECONDARY_HOVER)
send_btn = Button(1035, 725, 120, 52, "Send", YES, YES_HOVER)
change_username_btn = Button(445, 285, 180, 52, "Save Name")
change_password_btn = Button(445, 460, 205, 52, "Save Password")
profile_image_btn = Button(670, 460, 210, 52, "Profile Picture", SECONDARY, SECONDARY_HOVER)
delete_account_btn = Button(445, 595, 220, 54, "Delete Account", NO, NO_HOVER)

# =========================================
# APP STATE
# =========================================

current_user = load_current_user_from_state()
current_view = "main" if current_user else "signup"
message = ""
message_color = SUBTEXT
message_timer = 0
post_type = "lost_item"
post_urgent = False
show_my_posts = False
selected_image_path = ""
selected_post = None
pending_delete_item_id = None
confirm_delete_account = False
active_chat_id = None
active_chat_title = ""
saved_scroll_y = 0
saved_scroll_target = 0
main_panel_offset = 0.0
main_panel_target = 0

main_scroll_y = 0
profile_scroll_y = 0
profile_scroll_target = 0
leaderboard_scroll_y = 0
leaderboard_scroll_target = 0
chats_scroll_y = 0
chats_scroll_target = 0
messages_scroll_y = 0
messages_scroll_target = 0
settings_scroll_y = 0
settings_scroll_target = 0
personal_details_toggle_rect = pygame.Rect(0, 0, 0, 0)

# =========================================
# ACCOUNT FUNCTIONS
# =========================================

def create_account():
    global current_user, current_view
    username = signup_username.text.strip()
    password = signup_password.text

    if not username or not password:
        set_message("Enter a username and password.", ERROR)
        return

    if not signup_month.selected or not signup_day.selected or not signup_year.selected:
        set_message("Choose your full birthday.", ERROR)
        return

    if not signup_gender.selected:
        set_message("Choose a gender option.", ERROR)
        return

    birthday = f"{signup_month.selected} {signup_day.selected}, {signup_year.selected}"
    password_hash, salt = make_password(password)
    try:
        cursor.execute("""
        INSERT INTO users (username, password_hash, password_salt, birthday, gender)
        VALUES (?, ?, ?, ?, ?)
        """, (
            username,
            password_hash,
            salt,
            birthday,
            signup_gender.selected
        ))
        conn.commit()
        current_user = {"id": cursor.lastrowid, "username": username}
        set_state("current_user_id", current_user["id"])
        current_view = "main"
        set_message(f"Welcome, {username}.", SUCCESS)
        clear_auth_controls()
    except sqlite3.IntegrityError:
        set_message("That username is already taken.", ERROR)


def login_user():
    global current_user, current_view
    username = login_username.text.strip()
    password = login_password.text

    cursor.execute("""
    SELECT id, username, password_hash, password_salt
    FROM users WHERE username=?
    """, (username,))
    row = cursor.fetchone()

    if row and verify_password(password, row[2], row[3]):
        if not row[3]:
            password_hash, salt = make_password(password)
            cursor.execute(
                "UPDATE users SET password_hash=?, password_salt=? WHERE id=?",
                (password_hash, salt, row[0])
            )
            conn.commit()
        current_user = {"id": row[0], "username": row[1]}
        set_state("current_user_id", current_user["id"])
        current_view = "main"
        clear_auth_controls()
        set_message(f"Logged in as {current_user['username']}.", SUCCESS)
    else:
        set_message("Wrong username or password.", ERROR)


def logout_user():
    global current_user, current_view
    current_user = None
    set_state("current_user_id", "")
    current_view = "login"
    clear_auth_controls()
    set_message("Logged out.", SUBTEXT)


def delete_account():
    global current_user, current_view
    if not current_user:
        return
    user_id = current_user["id"]
    cursor.execute("DELETE FROM messages WHERE sender_id=?", (user_id,))
    cursor.execute("DELETE FROM chats WHERE owner_id=? OR requester_id=?", (user_id, user_id))
    cursor.execute("DELETE FROM items WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM bookmarks WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    current_user = None
    set_state("current_user_id", "")
    current_view = "signup"
    clear_auth_controls()
    set_message("Account deleted.", SUBTEXT, 90)


def change_username():
    global current_user
    if not current_user or not new_username_input.text.strip():
        set_message("Enter a new username.", ERROR)
        return
    try:
        cursor.execute(
            "UPDATE users SET username=? WHERE id=?",
            (new_username_input.text.strip(), current_user["id"])
        )
        conn.commit()
        current_user["username"] = new_username_input.text.strip()
        new_username_input.text = ""
        set_message("Username changed.", SUCCESS)
    except sqlite3.IntegrityError:
        set_message("That username is already taken.", ERROR)


def change_password():
    if not current_user:
        return
    cursor.execute(
        "SELECT password_hash, password_salt FROM users WHERE id=?",
        (current_user["id"],)
    )
    row = cursor.fetchone()
    if not row or not verify_password(old_password_input.text, row[0], row[1]):
        set_message("Current password is wrong.", ERROR)
        return
    if not new_password_input.text:
        set_message("Enter a new password.", ERROR)
        return
    password_hash, salt = make_password(new_password_input.text)
    cursor.execute(
        "UPDATE users SET password_hash=?, password_salt=? WHERE id=?",
        (password_hash, salt, current_user["id"])
    )
    conn.commit()
    old_password_input.text = ""
    new_password_input.text = ""
    set_message("Password changed.", SUCCESS)


def change_profile_picture():
    if not current_user:
        return
    path = image_picker()
    if path:
        cursor.execute(
            "UPDATE users SET profile_image=? WHERE id=?",
            (path, current_user["id"])
        )
        conn.commit()
        set_message("Profile picture updated.", SUCCESS)


def toggle_personal_details():
    row = current_user_row()
    if not row:
        return

    new_value = 0 if row[6] else 1
    cursor.execute(
        "UPDATE users SET display_personal_details=? WHERE id=?",
        (new_value, current_user["id"])
    )
    conn.commit()

    if new_value:
        set_message("Birthday and gender are visible.", SUCCESS)
    else:
        set_message("Birthday and gender are hidden.", SUBTEXT)


# =========================================
# POSTS + CHATS
# =========================================

def clear_post_form():
    global selected_image_path, post_urgent
    post_title.text = ""
    post_desc.text = ""
    post_location.text = ""
    selected_image_path = ""
    post_urgent = False
    post_category.selected = ""
    post_category.open = False
    post_category.scroll = 0


def add_post():
    if not current_user:
        set_message("Log in to post.", ERROR)
        return
    if not post_title.text.strip():
        set_message("Add a title first.", ERROR)
        return
    cursor.execute("""
    INSERT INTO items (title, description, location, image_path, user_id, post_type, category, is_urgent)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        post_title.text.strip(),
        post_desc.text.strip(),
        post_location.text.strip(),
        selected_image_path,
        current_user["id"],
        post_type,
        post_category.selected or "General",
        1 if post_urgent else 0
    ))
    conn.commit()
    clear_post_form()
    set_message("Post added.", SUCCESS)


def get_posts():
    if not current_user:
        return []
    query = search_input.text.lower()
    cursor.execute("""
    SELECT items.id, items.title, items.description, items.location,
           items.image_path, items.user_id, users.username, items.post_type,
           COALESCE(items.category, 'General'), COALESCE(items.is_urgent, 0)
    FROM items
    LEFT JOIN users ON items.user_id = users.id
    ORDER BY items.is_urgent DESC, items.id DESC
    """)
    posts = cursor.fetchall()
    results = []
    for item in posts:
        if show_my_posts and item[5] != current_user["id"]:
            continue

        if filter_category.selected and filter_category.selected != "All Categories":
            if item[8] != filter_category.selected:
                continue

        combined = " ".join(str(value or "") for value in item[1:10]).lower()
        score = sum(1 for word in query.split() if word in combined)
        if query == "" or score > 0:
            results.append((score, item))
    results.sort(reverse=True, key=lambda row: (row[0], row[1][0]))
    return [row[1] for row in results]


def delete_post(item_id):
    if not current_user:
        return False
    cursor.execute(
        "DELETE FROM items WHERE id=? AND user_id=?",
        (item_id, current_user["id"])
    )
    deleted = cursor.rowcount > 0
    if deleted:
        cursor.execute(
            "UPDATE users SET helped_count = helped_count + 1 WHERE id=?",
            (current_user["id"],)
        )
        cursor.execute("DELETE FROM messages WHERE chat_id IN (SELECT id FROM chats WHERE item_id=?)", (item_id,))
        cursor.execute("DELETE FROM chats WHERE item_id=?", (item_id,))
        cursor.execute("DELETE FROM bookmarks WHERE item_id=?", (item_id,))
    conn.commit()
    return deleted


def is_bookmarked(item_id):
    if not current_user:
        return False
    cursor.execute(
        "SELECT 1 FROM bookmarks WHERE user_id=? AND item_id=?",
        (current_user["id"], item_id)
    )
    return cursor.fetchone() is not None


def toggle_bookmark(item_id):
    if not current_user:
        return
    if is_bookmarked(item_id):
        cursor.execute(
            "DELETE FROM bookmarks WHERE user_id=? AND item_id=?",
            (current_user["id"], item_id)
        )
        set_message("Removed from saved posts.", SUBTEXT)
    else:
        cursor.execute(
            "INSERT OR IGNORE INTO bookmarks (user_id, item_id) VALUES (?, ?)",
            (current_user["id"], item_id)
        )
        set_message("Saved post.", SUCCESS)
    conn.commit()


def get_saved_posts():
    if not current_user:
        return []
    cursor.execute("""
    SELECT items.id, items.title, items.description, items.location,
           items.image_path, items.user_id, users.username, items.post_type,
           COALESCE(items.category, 'General'), COALESCE(items.is_urgent, 0)
    FROM bookmarks
    JOIN items ON bookmarks.item_id = items.id
    LEFT JOIN users ON items.user_id = users.id
    WHERE bookmarks.user_id=?
    ORDER BY bookmarks.created_at DESC
    """, (current_user["id"],))
    return cursor.fetchall()


def get_or_create_chat(item):
    is_forum = 1 if item[7] == "help_forum" else 0
    requester_id = 0 if is_forum else current_user["id"]
    cursor.execute("""
    SELECT id FROM chats
    WHERE item_id=? AND owner_id=? AND requester_id=? AND is_forum=?
    """, (item[0], item[5], requester_id, is_forum))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute("""
    INSERT INTO chats (item_id, owner_id, requester_id, is_forum)
    VALUES (?, ?, ?, ?)
    """, (item[0], item[5], requester_id, is_forum))
    conn.commit()
    return cursor.lastrowid


def open_chat_for_item(item):
    global active_chat_id, active_chat_title, current_view, messages_scroll_y, messages_scroll_target
    if not current_user:
        return
    active_chat_id = get_or_create_chat(item)
    active_chat_title = item[1] or "Chat"
    messages_scroll_y = 0
    messages_scroll_target = 0
    current_view = "chat"


def get_chats():
    if not current_user:
        return []
    cursor.execute("""
    SELECT chats.id, items.title, items.post_type, owner.username, other.username,
           chats.is_forum, chats.updated_at
    FROM chats
    JOIN items ON chats.item_id = items.id
    JOIN users owner ON chats.owner_id = owner.id
    LEFT JOIN users other ON chats.requester_id = other.id
    WHERE chats.is_forum = 1
       OR chats.owner_id = ?
       OR chats.requester_id = ?
    ORDER BY chats.updated_at DESC, chats.id DESC
    """, (current_user["id"], current_user["id"]))
    return cursor.fetchall()


def get_messages(chat_id):
    cursor.execute("""
    SELECT messages.body, messages.created_at, users.username
    FROM messages
    LEFT JOIN users ON messages.sender_id = users.id
    WHERE chat_id=?
    ORDER BY messages.id ASC
    """, (chat_id,))
    return cursor.fetchall()


def send_message():
    if not current_user or not active_chat_id or not chat_input.text.strip():
        return
    cursor.execute(
        "INSERT INTO messages (chat_id, sender_id, body) VALUES (?, ?, ?)",
        (active_chat_id, current_user["id"], chat_input.text.strip())
    )
    cursor.execute(
        "UPDATE chats SET updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (active_chat_id,)
    )
    conn.commit()
    chat_input.text = ""


def get_leaderboard():
    cursor.execute("""
    SELECT username, helped_count, profile_image
    FROM users
    ORDER BY helped_count DESC, username COLLATE NOCASE ASC
    LIMIT 100
    """)
    return cursor.fetchall()


def get_dashboard_stats():
    cursor.execute("SELECT COUNT(*) FROM items WHERE post_type='lost_item'")
    lost_items = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM items WHERE post_type='help_forum'")
    forum_posts = cursor.fetchone()[0]

    cursor.execute("SELECT COALESCE(SUM(helped_count), 0) FROM users")
    helped_total = cursor.fetchone()[0]

    return lost_items, forum_posts, helped_total


def get_user_items(user_id):
    cursor.execute("""
    SELECT id, title, description, location, image_path, post_type
    FROM items
    WHERE user_id=?
    ORDER BY id DESC
    """, (user_id,))
    return cursor.fetchall()


# =========================================
# DRAWING
# =========================================

def draw_header(title, show_back=False):
    if show_back:
        back_btn.draw(screen)
    else:
        leaderboard_btn.draw(screen)
    rendered = title_font.render(title, True, TEXT)
    screen.blit(rendered, (WIDTH // 2 - rendered.get_width() // 2, 35))
    if current_user and not show_back:
        profile_btn.draw(screen)
        logout_btn.draw(screen)
    if message:
        msg = small_font.render(message[:90], True, message_color)
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, 100))


def draw_auth_screen(signup=True):
    draw_soft_background(screen)
    leaderboard_btn.draw(screen)
    title = "Create Your Account" if signup else "Welcome Back"
    draw_centered_text(screen, title, title_font, TEXT, (WIDTH // 2, 120))
    pygame.draw.rect(screen, PANEL, (390, 155, 470, 425), border_radius=20)

    if signup:
        for box in [signup_username, signup_password]:
            box.draw(screen)
        for dropdown in signup_dropdowns:
            dropdown.draw_closed(screen)
        signup_btn.draw(screen)
        show_login_btn.draw(screen)
        for dropdown in signup_dropdowns:
            dropdown.draw_open(screen)
    else:
        for box in [login_username, login_password]:
            box.draw(screen)
        login_btn.draw(screen)
        show_signup_btn.draw(screen)

    if message:
        draw_centered_text(screen, message[:70], small_font, message_color, (WIDTH // 2, 620))


def draw_post_card(item, y, card_rects, x=670, w=515):
    card = pygame.Rect(x, y, w, 182)
    card_rects.append((card, item))
    color = TEAL if item[7] == "help_forum" else ACCENT
    pygame.draw.rect(screen, INPUT, card, border_radius=16)
    pygame.draw.rect(screen, color, card, 2, border_radius=16)

    image_rect = pygame.Rect(x + 20, y + 36, 104, 104)
    if item[4] and os.path.exists(item[4]):
        try:
            img = pygame.image.load(item[4])
            img = pygame.transform.scale(img, (104, 104))
            screen.blit(img, image_rect)
        except pygame.error:
            pygame.draw.rect(screen, BLACK, image_rect)
    else:
        pygame.draw.rect(screen, BLACK, image_rect)

    label = "Help Forum" if item[7] == "help_forum" else "Lost Item"
    if item[9]:
        pygame.draw.rect(screen, NO, (x + w - 110, y + 14, 82, 24), border_radius=12)
        draw_centered_text(screen, "Urgent", small_font, TEXT, (x + w - 69, y + 26))

    if is_bookmarked(item[0]):
        pygame.draw.circle(screen, GOLD, (x + w - 20, y + 26), 8)

    text_x = x + 145
    draw_text(screen, label, small_font, color, (text_x, y + 16))
    draw_text(screen, (item[1] or "")[:30], font, TEXT, (text_x, y + 44))
    draw_text(screen, f"Category: {(item[8] or 'General')[:28]}", small_font, TEAL, (text_x, y + 76))
    draw_text(screen, (item[2] or "")[:48], small_font, SUBTEXT, (text_x, y + 104))
    draw_text(screen, f"Area: {(item[3] or '')[:45]}", small_font, SUBTEXT, (text_x, y + 132))
    draw_text(screen, f"By: {item[6] or 'Unknown'}", small_font, SUBTEXT, (text_x, y + 158))


def draw_main_screen():
    draw_soft_background(screen)
    draw_header("Lost & Found")

    panel_w = 760
    create_x = int(245 + main_panel_offset)
    browse_x = int(1045 + main_panel_offset)
    create_center = create_x + panel_w // 2
    browse_center = browse_x + panel_w // 2

    pygame.draw.rect(screen, PANEL, (create_x, 150, panel_w, 620), border_radius=18)
    pygame.draw.rect(screen, PANEL, (browse_x, 150, panel_w, 620), border_radius=18)

    draw_text(screen, "Create a Post", font, TEXT, (create_x + 50, 178))
    draw_text(screen, "Browse Posts", font, TEXT, (browse_x + 50, 178))

    post_title.rect = pygame.Rect(create_x + 50, 225, 660, 52)
    post_desc.rect = pygame.Rect(create_x + 50, 300, 660, 52)
    post_location.rect = pygame.Rect(create_x + 50, 375, 660, 52)
    post_category.rect = pygame.Rect(create_x + 50, 440, 660, 52)
    set_centered_button_row(
        [post_type_btn, choose_image_btn],
        create_center,
        510,
        [190, 170],
        52,
        26
    )
    urgent_btn.rect = pygame.Rect(create_center - 135, 610, 270, 46)
    set_centered_button_row(
        [clear_form_btn, add_post_btn],
        create_center,
        690,
        [150, 150],
        58,
        34
    )
    search_input.rect = pygame.Rect(browse_x + 50, 225, 500, 52)
    clear_search_btn.rect = pygame.Rect(browse_x + 575, 225, 110, 52)
    filter_category.rect = pygame.Rect(browse_x + 50, 300, 310, 46)
    my_posts_btn.rect = pygame.Rect(browse_x + 390, 300, 160, 46)

    for box in [post_title, post_desc, post_location, search_input]:
        box.draw(screen)

    post_category.draw_closed(screen)
    post_type_btn.text = "Help Forum" if post_type == "help_forum" else "Lost Item"
    post_type_btn.draw(screen)
    choose_image_btn.draw(screen)
    clear_search_btn.draw(screen)
    my_posts_btn.text = "My Posts" if show_my_posts else "All Posts"
    my_posts_btn.draw(screen)
    filter_category.draw_closed(screen)

    img_text = "Image selected" if selected_image_path else "No image selected"
    img_surface = small_font.render(img_text, True, SUCCESS if selected_image_path else SUBTEXT)
    screen.blit(img_surface, (create_center - img_surface.get_width() // 2, 578))

    urgent_btn.text = "Urgent: On" if post_urgent else "Urgent: Off"
    urgent_btn.color = YES if post_urgent else NO
    urgent_btn.hover_color = YES_HOVER if post_urgent else NO_HOVER
    urgent_btn.draw(screen)

    clear_form_btn.draw(screen)
    add_post_btn.draw(screen)

    stats = get_dashboard_stats()
    stat_data = [
        ("Lost Items", stats[0], ACCENT),
        ("Forum Posts", stats[1], TEAL),
        ("Helped", stats[2], YES),
    ]
    for index, (label, value, color) in enumerate(stat_data):
        rect = pygame.Rect(browse_x + 70 + index * 205, 370, 165, 58)
        pygame.draw.rect(screen, INPUT, rect, border_radius=12)
        pygame.draw.rect(screen, color, rect, 2, border_radius=12)
        draw_centered_text(screen, str(value), font, color, (rect.centerx, rect.y + 20))
        draw_centered_text(screen, label, small_font, SUBTEXT, (rect.centerx, rect.y + 45))

    card_rects = []

    clip_rect = pygame.Rect(browse_x + 35, 440, 690, 300)
    screen.set_clip(clip_rect)
    y = 450 + main_scroll_y
    posts = get_posts()
    if not posts:
        draw_centered_text(screen, "No posts yet", font, SUBTEXT, clip_rect.center)
    for item in posts:
        draw_post_card(item, y, card_rects, browse_x + 50, 660)
        y += 205
    screen.set_clip(None)
    pygame.draw.rect(screen, BORDER, clip_rect, 1, border_radius=12)
    post_category.draw_open(screen)
    filter_category.draw_open(screen)
    return card_rects


def draw_action_modal():
    if not selected_post:
        return
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(OVERLAY)
    screen.blit(overlay, (0, 0))
    modal_rect = pygame.Rect(385, 275, 480, 285)
    pygame.draw.rect(screen, MODAL, modal_rect, border_radius=18)
    pygame.draw.rect(screen, BORDER, modal_rect, 2, border_radius=18)
    draw_centered_text(screen, "What would you like to do?", font, TEXT, (WIDTH // 2, 345))

    set_centered_button_row(
        [action_chat_btn, action_save_btn],
        WIDTH // 2,
        405,
        [150, 150],
        58,
        42
    )
    set_centered_button_row(
        [action_delete_btn, no_btn],
        WIDTH // 2,
        490,
        [150, 150],
        54,
        42
    )

    action_chat_btn.draw(screen)
    action_save_btn.text = "Unsave" if is_bookmarked(selected_post[0]) else "Save"
    action_save_btn.draw(screen)
    action_delete_btn.draw(screen, selected_post[5] == current_user["id"])
    no_btn.text = "Cancel"
    no_btn.draw(screen)


def draw_delete_modal():
    if pending_delete_item_id is None:
        return
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(OVERLAY)
    screen.blit(overlay, (0, 0))
    modal_rect = pygame.Rect(385, 300, 480, 260)
    pygame.draw.rect(screen, MODAL, modal_rect, border_radius=18)
    pygame.draw.rect(screen, BORDER, modal_rect, 2, border_radius=18)
    draw_centered_text(screen, "Has this item been found?", font, TEXT, (WIDTH // 2, 375))

    yes_btn.text = "Yes"
    no_btn.text = "No"
    set_centered_button_row(
        [yes_btn, no_btn],
        WIDTH // 2,
        455,
        [150, 150],
        58,
        42
    )

    yes_btn.draw(screen)
    no_btn.draw(screen)


def draw_delete_account_modal():
    if not confirm_delete_account:
        return

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(OVERLAY)
    screen.blit(overlay, (0, 0))

    modal_rect = pygame.Rect(355, 285, 540, 285)
    pygame.draw.rect(screen, MODAL, modal_rect, border_radius=18)
    pygame.draw.rect(screen, NO, modal_rect, 2, border_radius=18)

    draw_centered_text(screen, "Delete your account?", font, ERROR, (WIDTH // 2, 350))
    draw_centered_text(
        screen,
        "This removes your account, posts, and chats.",
        small_font,
        SUBTEXT,
        (WIDTH // 2, 390)
    )

    yes_btn.text = "Delete"
    no_btn.text = "Cancel"
    set_centered_button_row(
        [yes_btn, no_btn],
        WIDTH // 2,
        455,
        [160, 160],
        58,
        46
    )
    yes_btn.draw(screen)
    no_btn.draw(screen)


def draw_profile_screen():
    draw_soft_background(screen)
    draw_header("Your Profile", True)
    logout_btn.draw(screen)

    row = current_user_row()
    if not row:
        return []

    pygame.draw.rect(screen, PANEL, (65, 135, 390, 625), border_radius=18)
    pygame.draw.rect(screen, PANEL, (500, 135, 690, 625), border_radius=18)

    image_rect = pygame.Rect(185, 185, 150, 150)
    if row[5] and os.path.exists(row[5]):
        try:
            img = pygame.image.load(row[5])
            img = pygame.transform.scale(img, (150, 150))
            screen.blit(img, image_rect)
        except pygame.error:
            pygame.draw.circle(screen, SECONDARY, image_rect.center, 75)
    else:
        pygame.draw.circle(screen, SECONDARY, image_rect.center, 75)
        draw_centered_text(screen, row[1][:1].upper(), title_font, TEXT, image_rect.center)

    draw_centered_text(screen, row[1], font, TEXT, (260, 370))
    if row[6]:
        draw_text(screen, f"Birthday: {row[3] or 'Not set'}", small_font, SUBTEXT, (110, 420))
        draw_text(screen, f"Gender: {row[4] or 'Not set'}", small_font, SUBTEXT, (110, 450))
    else:
        draw_text(screen, "Personal details hidden", small_font, SUBTEXT, (110, 420))
    draw_text(screen, f"People helped: {row[2]}", font, SUCCESS, (110, 500))

    chats_btn.rect = pygame.Rect(105, 610, 300, 50)
    saved_btn.rect = pygame.Rect(105, 675, 135, 50)
    settings_btn.rect = pygame.Rect(270, 675, 135, 50)
    chats_btn.draw(screen)
    saved_btn.draw(screen)
    settings_btn.draw(screen)

    draw_text(screen, "Your Posts", font, TEXT, (530, 165))
    items = get_user_items(current_user["id"])
    clip_rect = pygame.Rect(520, 210, 640, 485)
    screen.set_clip(clip_rect)
    y = int(220 + profile_scroll_y)
    if not items:
        draw_centered_text(screen, "No active posts yet", font, SUBTEXT, (840, 465))
    for item in items:
        rect = pygame.Rect(540, y, 600, 108)
        pygame.draw.rect(screen, INPUT, rect, border_radius=14)
        pygame.draw.rect(screen, TEAL if item[5] == "help_forum" else ACCENT, rect, 2, border_radius=14)
        label = "Help Forum" if item[5] == "help_forum" else "Lost Item"
        draw_text(screen, label, small_font, TEAL if item[5] == "help_forum" else ACCENT, (560, y + 12))
        draw_text(screen, (item[1] or "")[:34], font, TEXT, (560, y + 38))
        draw_text(screen, f"Area: {(item[3] or '')[:55]}", small_font, SUBTEXT, (560, y + 75))
        y += 128
    screen.set_clip(None)
    pygame.draw.rect(screen, BORDER, clip_rect, 1, border_radius=12)


def draw_leaderboard_screen():
    draw_soft_background(screen)
    draw_header("Top 100 Helpers", True)
    rows = get_leaderboard()
    top_three = rows[:3]
    ticks = pygame.time.get_ticks()
    draw_leaderboard_particles(screen, ticks)

    pygame.draw.rect(screen, (36, 32, 62), (65, 125, 1120, 410), border_radius=22)
    pygame.draw.rect(screen, SECONDARY, (65, 125, 1120, 410), 2, border_radius=22)
    draw_centered_text(screen, "Most Helpful Finders", big_font, TEXT, (WIDTH // 2, 160))

    podium = [
        (top_three[1] if len(top_three) > 1 else None, SILVER, (95, 300, 280, 210), "2"),
        (top_three[0] if len(top_three) > 0 else None, GOLD, (485, 230, 280, 280), "1"),
        (top_three[2] if len(top_three) > 2 else None, BRONZE, (875, 330, 280, 180), "3"),
    ]
    pulse = 4 + int((math.sin(ticks / 330) + 1) * 4)

    for user, color, rect_values, rank in podium:
        rect = pygame.Rect(rect_values)
        if rank == "1":
            draw_first_place_orbit(screen, rect, ticks)

        shine = int((math.sin(ticks / 450 + int(rank)) + 1) * 18)
        fill = (
            min(255, INPUT[0] + shine),
            min(255, INPUT[1] + shine),
            min(255, INPUT[2] + shine)
        )

        pygame.draw.rect(screen, fill, rect, border_radius=18)
        pygame.draw.rect(screen, color, rect.inflate(pulse, pulse), 4, border_radius=18)
        pygame.draw.rect(screen, TEXT, rect.inflate(-18, -18), 1, border_radius=14)

        if rank == "1":
            crown_y = rect.y + 28 + int(math.sin(ticks / 260) * 4)
            draw_centered_text(screen, "*", title_font, GOLD, (rect.centerx - 26, crown_y))
            draw_centered_text(screen, "*", title_font, GOLD, (rect.centerx + 26, crown_y))
            draw_centered_text(screen, "#1", title_font, GOLD, (rect.centerx, rect.y + 56))
        else:
            draw_centered_text(screen, f"#{rank}", title_font, color, (rect.centerx, rect.y + 45))

        if user:
            avatar_size = 58 if rank == "1" else 48
            avatar_y = rect.y + 108 if rank == "1" else rect.y + 92
            draw_profile_avatar(screen, user[0], user[2], (rect.centerx, avatar_y), avatar_size, color)

            name_y = rect.y + 156 if rank == "1" else rect.y + 132
            helped_y = rect.y + 198 if rank == "1" else rect.y + 168
            draw_centered_text(screen, user[0][:18], font, TEXT, (rect.centerx, name_y))
            draw_centered_text(screen, f"{user[1]} helped", font, color, (rect.centerx, helped_y))
        else:
            draw_centered_text(screen, "No user yet", font, SUBTEXT, (rect.centerx, rect.y + 130))

    pygame.draw.rect(screen, PANEL, (205, 555, 840, 190), border_radius=18)
    draw_text(screen, "Full Rankings", font, TEXT, (235, 580))
    ranking_clip = pygame.Rect(225, 620, 800, 105)
    screen.set_clip(ranking_clip)
    y = int(625 + leaderboard_scroll_y)
    for index, row in enumerate(rows, start=1):
        color = GOLD if index == 1 else SILVER if index == 2 else BRONZE if index == 3 else TEAL
        draw_text(screen, f"#{index}", font, color, (245, y))
        draw_text(screen, row[0], font, TEXT, (330, y))
        draw_text(screen, f"{row[1]} people helped", font, SUBTEXT, (735, y))
        y += 32
    if not rows:
        draw_centered_text(screen, "No helpers yet", font, SUBTEXT, (WIDTH // 2, 670))
    screen.set_clip(None)
    pygame.draw.rect(screen, BORDER, ranking_clip, 1, border_radius=10)


def draw_chats_screen():
    draw_soft_background(screen)
    draw_header("Chats", True)
    chats = get_chats()
    chat_rects = []
    pygame.draw.rect(screen, PANEL, (170, 135, 910, 610), border_radius=18)
    clip_rect = pygame.Rect(205, 170, 840, 535)
    screen.set_clip(clip_rect)
    y = int(180 + chats_scroll_y)
    if not chats:
        draw_centered_text(screen, "No chats yet", font, SUBTEXT, (WIDTH // 2, 440))
    for chat in chats:
        rect = pygame.Rect(225, y, 800, 92)
        chat_rects.append((rect, chat))
        pygame.draw.rect(screen, INPUT, rect, border_radius=14)
        pygame.draw.rect(screen, TEAL if chat[5] else ACCENT, rect, 2, border_radius=14)
        label = "Forum Chat" if chat[5] else "Private Chat"
        other = "Everyone" if chat[5] else (chat[4] or chat[3] or "Unknown")
        draw_text(screen, label, small_font, TEAL if chat[5] else ACCENT, (250, y + 12))
        draw_text(screen, (chat[1] or "Chat")[:48], font, TEXT, (250, y + 36))
        draw_text(screen, f"With: {other}", small_font, SUBTEXT, (250, y + 66))
        y += 112
    screen.set_clip(None)
    return chat_rects


def draw_saved_screen():
    draw_soft_background(screen)
    draw_header("Saved Posts", True)

    saved_posts = get_saved_posts()
    card_rects = []

    pygame.draw.rect(screen, PANEL, (220, 135, 810, 610), border_radius=18)
    draw_text(screen, "Posts you saved for later", font, TEXT, (255, 165))

    clip_rect = pygame.Rect(240, 205, 770, 500)
    screen.set_clip(clip_rect)
    y = int(215 + saved_scroll_y)

    if not saved_posts:
        draw_centered_text(screen, "No saved posts yet", font, SUBTEXT, (WIDTH // 2, 440))

    for item in saved_posts:
        card = pygame.Rect(270, y, 710, 150)
        card_rects.append((card, item))
        color = TEAL if item[7] == "help_forum" else ACCENT
        pygame.draw.rect(screen, INPUT, card, border_radius=16)
        pygame.draw.rect(screen, color, card, 2, border_radius=16)

        label = "Help Forum" if item[7] == "help_forum" else "Lost Item"
        draw_text(screen, label, small_font, color, (295, y + 15))
        if item[9]:
            draw_text(screen, "Urgent", small_font, ERROR, (890, y + 15))
        draw_text(screen, (item[1] or "")[:42], font, TEXT, (295, y + 45))
        draw_text(screen, f"Category: {(item[8] or 'General')[:30]}", small_font, TEAL, (295, y + 80))
        draw_text(screen, f"Area: {(item[3] or '')[:55]}", small_font, SUBTEXT, (295, y + 110))
        y += 170

    screen.set_clip(None)
    pygame.draw.rect(screen, BORDER, clip_rect, 1, border_radius=12)
    return card_rects


def draw_chat_screen():
    draw_soft_background(screen)
    draw_header(active_chat_title[:35] or "Chat", True)
    pygame.draw.rect(screen, PANEL, (210, 130, 830, 570), border_radius=18)
    clip_rect = pygame.Rect(235, 155, 780, 510)
    screen.set_clip(clip_rect)
    y = int(170 + messages_scroll_y)
    messages = get_messages(active_chat_id) if active_chat_id else []
    if not messages:
        draw_centered_text(screen, "No messages yet", font, SUBTEXT, (WIDTH // 2, 410))
    for body, created_at, username in messages:
        rect = pygame.Rect(260, y, 720, 78)
        pygame.draw.rect(screen, INPUT, rect, border_radius=14)
        draw_text(screen, f"{username or 'Unknown'} - {created_at[:16]}", small_font, TEAL, (280, y + 10))
        draw_text(screen, body[:88], font, TEXT, (280, y + 36))
        y += 95
    screen.set_clip(None)
    pygame.draw.rect(screen, BORDER, clip_rect, 1, border_radius=10)
    chat_input.draw(screen)
    send_btn.draw(screen)


def draw_settings_screen():
    global personal_details_toggle_rect

    draw_soft_background(screen)
    draw_header("Settings", True)

    viewport = pygame.Rect(155, 130, 940, 625)
    pygame.draw.rect(screen, PANEL, viewport, border_radius=18)

    screen.set_clip(viewport)
    y = int(175 + settings_scroll_y)
    row = current_user_row()

    account_box = pygame.Rect(220, y, 810, 170)
    pygame.draw.rect(screen, PANEL_2, account_box, border_radius=16)
    pygame.draw.rect(screen, ACCENT, account_box, 2, border_radius=16)
    draw_text(screen, "Account Name", font, TEXT, (260, y + 25))
    draw_text(screen, "Change the username people see on posts and chats.", small_font, SUBTEXT, (260, y + 58))
    new_username_input.rect = pygame.Rect(260, y + 90, 410, 50)
    change_username_btn.rect = pygame.Rect(710, y + 90, 220, 50)
    new_username_input.draw(screen)
    change_username_btn.draw(screen)

    security_y = y + 205
    security_box = pygame.Rect(220, security_y, 810, 245)
    pygame.draw.rect(screen, PANEL_2, security_box, border_radius=16)
    pygame.draw.rect(screen, TEAL, security_box, 2, border_radius=16)
    draw_text(screen, "Security", font, TEXT, (260, security_y + 25))
    draw_text(screen, "Update your password to keep your account protected.", small_font, SUBTEXT, (260, security_y + 58))
    old_password_input.rect = pygame.Rect(260, security_y + 90, 410, 50)
    new_password_input.rect = pygame.Rect(260, security_y + 155, 410, 50)
    change_password_btn.rect = pygame.Rect(710, security_y + 122, 220, 58)
    old_password_input.draw(screen)
    new_password_input.draw(screen)
    change_password_btn.draw(screen)

    profile_y = y + 485
    profile_box = pygame.Rect(220, profile_y, 810, 170)
    pygame.draw.rect(screen, PANEL_2, profile_box, border_radius=16)
    pygame.draw.rect(screen, SECONDARY, profile_box, 2, border_radius=16)
    draw_text(screen, "Profile Picture", font, TEXT, (260, profile_y + 25))
    draw_text(screen, "Choose an image that helps friends recognize your account.", small_font, SUBTEXT, (260, profile_y + 58))
    profile_image_btn.rect = pygame.Rect(260, profile_y + 92, 260, 52)
    profile_image_btn.draw(screen)

    privacy_y = y + 690
    privacy_box = pygame.Rect(220, privacy_y, 810, 170)
    pygame.draw.rect(screen, PANEL_2, privacy_box, border_radius=16)
    pygame.draw.rect(screen, YES if row[6] else NO, privacy_box, 2, border_radius=16)
    draw_text(screen, "Personal Details", font, TEXT, (260, privacy_y + 25))
    draw_text(
        screen,
        "Choose whether your birthday and gender appear on your profile.",
        small_font,
        SUBTEXT,
        (260, privacy_y + 58)
    )
    draw_text(screen, "Show birthday and gender", font, TEXT, (260, privacy_y + 103))
    personal_details_toggle_rect = pygame.Rect(820, privacy_y + 96, 92, 46)
    draw_toggle(screen, personal_details_toggle_rect, bool(row[6]))

    danger_y = y + 895
    danger_box = pygame.Rect(220, danger_y, 810, 185)
    pygame.draw.rect(screen, PANEL_2, danger_box, border_radius=16)
    pygame.draw.rect(screen, NO, danger_box, 2, border_radius=16)
    draw_text(screen, "Danger Zone", font, ERROR, (260, danger_y + 25))
    draw_text(screen, "Deleting your account removes your posts and chats from this app.", small_font, SUBTEXT, (260, danger_y + 58))
    delete_account_btn.rect = pygame.Rect(260, danger_y + 100, 260, 54)
    delete_account_btn.draw(screen)
    draw_text(screen, "Tip: log out if this is a shared computer.", small_font, SUBTEXT, (560, danger_y + 116))

    screen.set_clip(None)
    pygame.draw.rect(screen, BORDER, viewport, 3, border_radius=18)


# =========================================
# MAIN LOOP
# =========================================

running = True
while running:
    if message_timer > 0:
        message_timer -= 1
        if message_timer == 0:
            message = ""

    for input_box in all_inputs:
        input_box.update()

    for dropdown in [signup_month, signup_day, signup_year, signup_gender, post_category, filter_category]:
        dropdown.update()

    profile_scroll_y += (profile_scroll_target - profile_scroll_y) * 0.18
    leaderboard_scroll_y += (leaderboard_scroll_target - leaderboard_scroll_y) * 0.18
    chats_scroll_y += (chats_scroll_target - chats_scroll_y) * 0.18
    messages_scroll_y += (messages_scroll_target - messages_scroll_y) * 0.18
    settings_scroll_y += (settings_scroll_target - settings_scroll_y) * 0.18
    saved_scroll_y += (saved_scroll_target - saved_scroll_y) * 0.18

    if current_view == "main":
        target_offset = -800 if main_panel_target else 0
        main_panel_offset += (target_offset - main_panel_offset) * 0.12
        if abs(target_offset - main_panel_offset) < 0.5:
            main_panel_offset = float(target_offset)

    card_rects = []
    chat_rects = []
    saved_rects = []

    if current_view == "signup":
        draw_auth_screen(True)
    elif current_view == "login":
        draw_auth_screen(False)
    elif current_view == "leaderboard":
        draw_leaderboard_screen()
    elif current_view == "profile":
        draw_profile_screen()
    elif current_view == "settings":
        draw_settings_screen()
        draw_delete_account_modal()
    elif current_view == "chats":
        chat_rects = draw_chats_screen()
    elif current_view == "saved":
        saved_rects = draw_saved_screen()
        draw_action_modal()
        draw_delete_modal()
    elif current_view == "chat":
        draw_chat_screen()
    else:
        card_rects = draw_main_screen()
        draw_action_modal()
        draw_delete_modal()

    update_mouse_cursor()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        modal_open = selected_post is not None or pending_delete_item_id is not None or confirm_delete_account

        if confirm_delete_account:
            if yes_btn.clicked(event):
                yes_btn.text = "Yes"
                no_btn.text = "No"
                confirm_delete_account = False
                delete_account()
            elif no_btn.clicked(event):
                yes_btn.text = "Yes"
                no_btn.text = "No"
                confirm_delete_account = False
            continue

        if pending_delete_item_id is not None:
            if yes_btn.clicked(event):
                yes_btn.text = "Yes"
                if delete_post(pending_delete_item_id):
                    set_message("Item marked found and removed.", SUCCESS)
                pending_delete_item_id = None
            elif no_btn.clicked(event):
                no_btn.text = "No"
                pending_delete_item_id = None
            continue

        if selected_post is not None:
            if action_chat_btn.clicked(event):
                item = selected_post
                selected_post = None
                open_chat_for_item(item)
            elif action_save_btn.clicked(event):
                toggle_bookmark(selected_post[0])
                selected_post = None
            elif action_delete_btn.clicked(event, selected_post[5] == current_user["id"]):
                pending_delete_item_id = selected_post[0]
                selected_post = None
            elif no_btn.clicked(event):
                selected_post = None
            continue

        if current_view in ("signup", "login"):
            dropdown_used = False
            if current_view == "signup":
                open_dropdowns = [dropdown for dropdown in signup_dropdowns if dropdown.open]

                for dropdown in open_dropdowns:
                    if dropdown.handle_event(event):
                        dropdown_used = True
                        break

                if open_dropdowns and event.type == pygame.MOUSEBUTTONDOWN:
                    dropdown_used = True

                if not dropdown_used:
                    for dropdown in signup_dropdowns:
                        if dropdown.handle_event(event):
                            dropdown_used = True
                            break

            if dropdown_used:
                continue

            visible_auth_boxes = (
                [signup_username, signup_password]
                if current_view == "signup"
                else [login_username, login_password]
            )

            for box in visible_auth_boxes:
                box.handle_event(event)

            if leaderboard_btn.clicked(event):
                deactivate_auth_controls()
                current_view = "leaderboard"
                continue

            if signup_btn.clicked(event, current_view == "signup"):
                create_account()
                continue

            if show_login_btn.clicked(event, current_view == "signup"):
                clear_auth_controls()
                current_view = "login"
                continue

            if login_btn.clicked(event, current_view == "login"):
                login_user()
                continue

            if show_signup_btn.clicked(event, current_view == "login"):
                clear_auth_controls()
                current_view = "signup"
                continue

            continue

        if back_btn.clicked(event, current_view not in ("main", "signup", "login")):
            current_view = "main" if current_user else "login"
            continue

        if current_view == "leaderboard":
            if event.type == pygame.MOUSEWHEEL:
                leaderboard_scroll_target += event.y * 35
            continue

        if current_view == "profile":
            if event.type == pygame.MOUSEWHEEL:
                profile_scroll_target += event.y * 35
            if chats_btn.clicked(event):
                current_view = "chats"
            if saved_btn.clicked(event):
                current_view = "saved"
                saved_scroll_y = 0
                saved_scroll_target = 0
            if settings_btn.clicked(event):
                current_view = "settings"
            if logout_btn.clicked(event):
                logout_user()
            continue

        if current_view == "settings":
            if event.type == pygame.MOUSEWHEEL:
                settings_scroll_target += event.y * 35
                settings_scroll_target = max(-620, min(0, settings_scroll_target))

            settings_viewport = pygame.Rect(155, 130, 940, 625)
            inside_settings = (
                event.type != pygame.MOUSEBUTTONDOWN
                or settings_viewport.collidepoint(event.pos)
            )

            if inside_settings:
                for box in [new_username_input, old_password_input, new_password_input]:
                    box.handle_event(event)

            can_click_settings = (
                event.type == pygame.MOUSEBUTTONDOWN
                and settings_viewport.collidepoint(event.pos)
            )

            if change_username_btn.clicked(event, can_click_settings):
                change_username()
            if change_password_btn.clicked(event, can_click_settings):
                change_password()
            if profile_image_btn.clicked(event, can_click_settings):
                change_profile_picture()
                continue

            if (
                can_click_settings
                and personal_details_toggle_rect.collidepoint(event.pos)
            ):
                toggle_personal_details()
                continue

            if delete_account_btn.clicked(event, can_click_settings):
                confirm_delete_account = True
            continue

        if current_view == "chats":
            if event.type == pygame.MOUSEWHEEL:
                chats_scroll_target += event.y * 35
            if event.type == pygame.MOUSEBUTTONDOWN:
                for rect, chat in chat_rects:
                    if rect.collidepoint(event.pos):
                        active_chat_id = chat[0]
                        active_chat_title = chat[1] or "Chat"
                        current_view = "chat"
                        messages_scroll_y = 0
                        messages_scroll_target = 0
            continue

        if current_view == "saved":
            if event.type == pygame.MOUSEWHEEL:
                saved_scroll_target += event.y * 35
            if event.type == pygame.MOUSEBUTTONDOWN:
                for rect, item in saved_rects:
                    if rect.collidepoint(event.pos):
                        selected_post = item
                        break
            continue

        if current_view == "chat":
            chat_input.handle_event(event)
            if event.type == pygame.MOUSEWHEEL:
                messages_scroll_target += event.y * 35
            if send_btn.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN):
                send_message()
            continue

        if leaderboard_btn.clicked(event):
            current_view = "leaderboard"
            continue
        if profile_btn.clicked(event, current_user is not None):
            current_view = "profile"
            profile_scroll_y = 0
            profile_scroll_target = 0
            continue
        if logout_btn.clicked(event, current_user is not None):
            logout_user()
            continue

        open_main_dropdowns = [dropdown for dropdown in [post_category, filter_category] if dropdown.open]
        if open_main_dropdowns:
            for dropdown in open_main_dropdowns:
                if dropdown.handle_event(event):
                    break
            if event.type == pygame.MOUSEBUTTONDOWN:
                continue

        if post_category.handle_event(event):
            continue
        if filter_category.handle_event(event):
            continue

        if event.type == pygame.MOUSEWHEEL and current_user:
            main_panel_target = 1 if event.y < 0 else 0
            continue

        for box in [post_title, post_desc, post_location, search_input]:
            box.handle_event(event)

        if clear_search_btn.clicked(event):
            search_input.text = ""
            search_input.active = False
            filter_category.selected = ""
            show_my_posts = False
            continue

        if clear_form_btn.clicked(event):
            clear_post_form()
            set_message("Post form cleared.", SUBTEXT)
            continue

        if post_type_btn.clicked(event):
            post_type = "help_forum" if post_type == "lost_item" else "lost_item"
            continue

        if urgent_btn.clicked(event):
            post_urgent = not post_urgent
            continue

        if my_posts_btn.clicked(event):
            show_my_posts = not show_my_posts
            continue

        if choose_image_btn.clicked(event):
            path = image_picker()
            if path:
                selected_image_path = path
                set_message("Image selected.", SUCCESS)
            continue

        if add_post_btn.clicked(event):
            add_post()
            continue

        if event.type == pygame.MOUSEBUTTONDOWN and current_user:
            for card, item in card_rects:
                if card.collidepoint(event.pos):
                    selected_post = item
                    break

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
conn.close()