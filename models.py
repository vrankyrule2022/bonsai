from datetime import datetime, timedelta, timezone


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

from extensions import db
from sqlalchemy import UniqueConstraint
from sqlalchemy.sql import func


class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True, index=True)
    email = db.Column(db.String(100), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    city = db.Column(db.String(100))
    bio = db.Column(db.Text)
    profile_image = db.Column(db.String(500))
    cover_image = db.Column(db.String(500))
    store_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    plants = db.relationship("Plant", back_populates="owner", cascade="all, delete-orphan")
    posts = db.relationship("Post", back_populates="user", cascade="all, delete-orphan")
    comments = db.relationship("Comment", back_populates="user", cascade="all, delete-orphan")
    likes = db.relationship("Like", back_populates="user", cascade="all, delete-orphan")
    watchlist_items = db.relationship("Watchlist", back_populates="user", cascade="all, delete-orphan")
    bids = db.relationship("Bid", back_populates="user", cascade="all, delete-orphan")
    stories = db.relationship("Story", back_populates="user", cascade="all, delete-orphan")
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="Notification.user_id",
    )

    @property
    def display_name(self):
        return self.store_name or self.username

    @property
    def avatar_initial(self):
        return (self.username or "?")[0].upper()


class Plant(db.Model):
    __tablename__ = "plants"

    plant_id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    species = db.Column(db.String(120))
    age_years = db.Column(db.Integer)
    city = db.Column(db.String(100))
    description = db.Column(db.Text)
    status = db.Column(db.String(30), nullable=False, default="showcase")
    price = db.Column(db.Numeric(10, 2))
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    owner = db.relationship("User", back_populates="plants")
    images = db.relationship(
        "PlantImage",
        back_populates="plant",
        cascade="all, delete-orphan",
        order_by="PlantImage.display_order",
    )
    posts = db.relationship("Post", back_populates="plant", cascade="all, delete-orphan")
    stories = db.relationship(
        "Story",
        back_populates="plant",
        cascade="all, delete-orphan",
        order_by="Story.created_at.desc()",
    )
    auctions = db.relationship("Auction", back_populates="plant", cascade="all, delete-orphan")
    watchers = db.relationship("Watchlist", back_populates="plant", cascade="all, delete-orphan")

    @property
    def primary_image(self):
        return self.images[0] if self.images else None

    @property
    def active_story(self):
        now = utc_now()
        for story in self.stories:
            if story.expires_at and story.expires_at >= now:
                return story
        return self.stories[0] if self.stories else None


class PlantImage(db.Model):
    __tablename__ = "plant_images"

    image_id = db.Column(db.Integer, primary_key=True)
    plant_id = db.Column(db.Integer, db.ForeignKey("plants.plant_id", ondelete="CASCADE"), nullable=False, index=True)
    image_url = db.Column(db.String(500), nullable=False)
    alt_text = db.Column(db.String(255))
    display_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    plant = db.relationship("Plant", back_populates="images")


class Post(db.Model):
    __tablename__ = "posts"

    post_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    plant_id = db.Column(db.Integer, db.ForeignKey("plants.plant_id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(120))
    caption = db.Column(db.Text, nullable=False)
    post_type = db.Column(db.String(40), nullable=False, default="progress")
    tags = db.Column(db.String(255))
    is_sale = db.Column(db.Boolean, nullable=False, default=False)
    auction_enabled = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(30), nullable=False, default="published")
    views = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp(), index=True)

    user = db.relationship("User", back_populates="posts")
    plant = db.relationship("Plant", back_populates="posts")
    comments = db.relationship(
        "Comment",
        back_populates="post",
        cascade="all, delete-orphan",
        order_by="Comment.created_at.asc()",
    )
    likes = db.relationship("Like", back_populates="post", cascade="all, delete-orphan")
    auctions = db.relationship("Auction", back_populates="post", cascade="all, delete-orphan")
    story = db.relationship("Story", back_populates="post", uselist=False, cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="post", cascade="all, delete-orphan")

    @property
    def tag_list(self):
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(",") if tag.strip()]

    @property
    def active_auction(self):
        for auction in self.auctions:
            if auction.status in {"upcoming", "live", "reserve_met"}:
                return auction
        return self.auctions[0] if self.auctions else None

    @property
    def display_story(self):
        return self.story or self.plant.active_story


class Story(db.Model):
    __tablename__ = "stories"

    story_id = db.Column(db.Integer, primary_key=True)
    plant_id = db.Column(db.Integer, db.ForeignKey("plants.plant_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.post_id", ondelete="CASCADE"), index=True)
    title = db.Column(db.String(120), nullable=False)
    image_url = db.Column(db.String(500))
    status = db.Column(db.String(40), nullable=False, default="active")
    extension_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())
    expires_at = db.Column(db.DateTime, nullable=False)

    plant = db.relationship("Plant", back_populates="stories")
    user = db.relationship("User", back_populates="stories")
    post = db.relationship("Post", back_populates="story")

    @property
    def remaining_life(self):
        delta = self.expires_at - utc_now()
        if delta.total_seconds() <= 0:
            return "expired"
        if delta.days >= 1:
            return f"{delta.days} days left"
        hours = max(1, int(delta.total_seconds() // 3600))
        return f"{hours} hours left"

    @property
    def meta(self):
        return f"{self.extension_count} extensions"

    def extend_for_like(self, days=1, max_days=45):
        latest_allowed = utc_now() + timedelta(days=max_days)
        proposed = self.expires_at + timedelta(days=days)
        self.expires_at = min(proposed, latest_allowed)
        self.extension_count += 1


class Comment(db.Model):
    __tablename__ = "comments"

    comment_id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.post_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    comment = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    post = db.relationship("Post", back_populates="comments")
    user = db.relationship("User", back_populates="comments")


class Like(db.Model):
    __tablename__ = "likes"
    __table_args__ = (UniqueConstraint("post_id", "user_id", name="uq_likes_post_user"),)

    like_id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.post_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    post = db.relationship("Post", back_populates="likes")
    user = db.relationship("User", back_populates="likes")


class Watchlist(db.Model):
    __tablename__ = "watchlist"
    __table_args__ = (UniqueConstraint("plant_id", "user_id", name="uq_watchlist_plant_user"),)

    watchlist_id = db.Column(db.Integer, primary_key=True)
    plant_id = db.Column(db.Integer, db.ForeignKey("plants.plant_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    plant = db.relationship("Plant", back_populates="watchers")
    user = db.relationship("User", back_populates="watchlist_items")


class Auction(db.Model):
    __tablename__ = "auctions"

    auction_id = db.Column(db.Integer, primary_key=True)
    plant_id = db.Column(db.Integer, db.ForeignKey("plants.plant_id", ondelete="CASCADE"), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.post_id", ondelete="CASCADE"), nullable=False, index=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    starting_bid = db.Column(db.Numeric(10, 2), nullable=False)
    reserve_price = db.Column(db.Numeric(10, 2))
    minimum_increment = db.Column(db.Numeric(10, 2), nullable=False, default=500)
    buy_now_price = db.Column(db.Numeric(10, 2))
    status = db.Column(db.String(30), nullable=False, default="upcoming")
    starts_at = db.Column(db.DateTime)
    ends_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    plant = db.relationship("Plant", back_populates="auctions")
    post = db.relationship("Post", back_populates="auctions")
    seller = db.relationship("User")
    bids = db.relationship(
        "Bid",
        back_populates="auction",
        cascade="all, delete-orphan",
        order_by="Bid.bid_amount.desc()",
    )

    @property
    def label(self):
        labels = {
            "upcoming": "Auction starts soon",
            "live": "Live auction",
            "reserve_met": "Reserve met",
            "sold": "Sold",
            "ended": "Ended",
        }
        return labels.get(self.status, self.status.title())

    @property
    def current_bid_amount(self):
        return self.bids[0].bid_amount if self.bids else self.starting_bid

    @property
    def bid_count(self):
        return len(self.bids)


class Bid(db.Model):
    __tablename__ = "bids"

    bid_id = db.Column(db.Integer, primary_key=True)
    auction_id = db.Column(db.Integer, db.ForeignKey("auctions.auction_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    bid_amount = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp())

    auction = db.relationship("Auction", back_populates="bids")
    user = db.relationship("User", back_populates="bids")


class Notification(db.Model):
    __tablename__ = "notifications"

    notification_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="SET NULL"), index=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.post_id", ondelete="CASCADE"), index=True)
    plant_id = db.Column(db.Integer, db.ForeignKey("plants.plant_id", ondelete="CASCADE"), index=True)
    kind = db.Column(db.String(40), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=func.current_timestamp(), index=True)

    user = db.relationship("User", back_populates="notifications", foreign_keys=[user_id])
    actor = db.relationship("User", foreign_keys=[actor_id])
    post = db.relationship("Post", back_populates="notifications")
    plant = db.relationship("Plant")
