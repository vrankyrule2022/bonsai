from datetime import datetime, timedelta, timezone


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

from sqlalchemy import text

from app import app
from extensions import bcrypt, db
from models import (
    Auction,
    Bid,
    Comment,
    Like,
    Notification,
    Plant,
    PlantImage,
    Post,
    Story,
    User,
    Watchlist,
)


IMAGE_POOL = [
    "https://images.unsplash.com/photo-1512428813834-c702c7702b78?auto=format&fit=crop&w=1400&q=90",
    "https://images.unsplash.com/photo-1459411621453-7b03977f4bfc?auto=format&fit=crop&w=1400&q=90",
    "https://images.unsplash.com/photo-1509423350716-97f2360af8e4?auto=format&fit=crop&w=1400&q=88",
    "https://images.unsplash.com/photo-1557090495-fc9312e77b28?auto=format&fit=crop&w=1400&q=88",
    "https://images.unsplash.com/photo-1501004318641-b39e6451bec6?auto=format&fit=crop&w=1400&q=88",
    "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1400&q=88",
]


def reset_database():
    db.session.execute(text("SET FOREIGN_KEY_CHECKS=0"))
    for table in [
        "notifications",
        "bids",
        "auctions",
        "watchlist",
        "likes",
        "comments",
        "stories",
        "post_images",
        "plant_images",
        "posts",
        "plants",
        "users",
    ]:
        db.session.execute(text(f"DROP TABLE IF EXISTS {table}"))
    db.session.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    db.session.commit()
    db.create_all()


def make_user(username, email, full_name, store_name, city, bio, profile_image, cover_image):
    return User(
        username=username,
        email=email,
        password_hash=bcrypt.generate_password_hash("test123").decode("utf-8"),
        full_name=full_name,
        store_name=store_name,
        city=city,
        bio=bio,
        profile_image=profile_image,
        cover_image=cover_image,
    )


def seed_users():
    users = [
        make_user(
            "testaccount",
            "testaccount@example.com",
            "Test Collector",
            "Test Garden",
            "Mumbai",
            "Learning bonsai through progress stories and patient collecting.",
            IMAGE_POOL[4],
            IMAGE_POOL[0],
        ),
        make_user("aranya", "aranya@example.com", "Aranya Studio", "Aranya Studio", "Jaipur", "Slow-grown trees with quiet movement and visible history.", IMAGE_POOL[4], IMAGE_POOL[1]),
        make_user("rootstone", "rootstone@example.com", "Root & Stone", "Root & Stone", "Pune", "Nursery material, rescues, and cascade junipers.", IMAGE_POOL[5], IMAGE_POOL[2]),
        make_user("delhibonsai", "delhi@example.com", "Delhi Bonsai Works", "Delhi Bonsai Works", "Delhi", "Maples, ficus, and long-term refinement work.", IMAGE_POOL[0], IMAGE_POOL[3]),
        make_user("greenroom", "greenroom@example.com", "Green Room", "Green Room", "Bengaluru", "Indoor bonsai and care-first teaching.", IMAGE_POOL[2], IMAGE_POOL[4]),
        make_user("rahul", "rahul@example.com", "Rahul Mehta", "Rahul's Bench", "Ahmedabad", "Collector focused on provenance and old trunks.", IMAGE_POOL[1], IMAGE_POOL[5]),
        make_user("alex", "alex@example.com", "Alex Dsouza", "Alex Collection", "Goa", "Following rescue projects and auctions.", IMAGE_POOL[3], IMAGE_POOL[0]),
        make_user("mira", "mira@example.com", "Mira Sen", "Mira Bonsai Notes", "Kolkata", "Writing care notes and seasonal observations.", IMAGE_POOL[5], IMAGE_POOL[1]),
    ]
    db.session.add_all(users)
    db.session.flush()
    return users


def seed_plants(users):
    growers = users[1:5]
    plant_specs = [
        ("Deshojo Maple", "Acer palmatum", 11, "progress", 8750),
        ("Cascade Juniper", "Juniperus chinensis", 18, "auction", 16800),
        ("Tiger Bark Ficus", "Ficus microcarpa", 8, "showcase", 4200),
        ("Chinese Elm Starter", "Ulmus parvifolia", 5, "sale", 2850),
        ("Ficus Rescue", "Ficus retusa", 14, "rescue", 5200),
        ("Black Pine", "Pinus thunbergii", 22, "auction", 38500),
        ("Bougainvillea", "Bougainvillea glabra", 9, "sale", 6750),
        ("Premna Microphylla", "Premna microphylla", 7, "progress", 5400),
        ("Itoigawa Juniper", "Juniperus chinensis", 12, "auction", 14900),
        ("Jade Bonsai", "Portulacaria afra", 10, "showcase", 3200),
        ("Trident Maple", "Acer buergerianum", 10, "progress", 11200),
        ("Boxwood Rescue", "Buxus microphylla", 16, "rescue", 7200),
    ]

    plants = []
    for index, (title, species, age, status, price) in enumerate(plant_specs):
        owner = growers[index % len(growers)]
        plant = Plant(
            owner_id=owner.user_id,
            title=title,
            species=species,
            age_years=age,
            city=owner.city,
            status=status,
            price=price,
            description=f"{title} documented through styling, care, and seasonal growth updates.",
        )
        db.session.add(plant)
        db.session.flush()
        for offset in range(2):
            db.session.add(
                PlantImage(
                    plant_id=plant.plant_id,
                    image_url=IMAGE_POOL[(index + offset) % len(IMAGE_POOL)],
                    alt_text=f"{title} photograph {offset + 1}",
                    display_order=offset,
                )
            )
        plants.append(plant)
    db.session.flush()
    return plants


def seed_posts(plants):
    captions = [
        "First repot after two seasons of branch selection. The nebari is finally starting to read with the trunk.",
        "Cleaned the cascade line before the weekend auction. Letting the lower branch breathe changed the whole tree.",
        "A quiet indoor update after pruning. The canopy is compact again without losing character.",
        "Starter material with honest roots and a forgiving shape for a first bonsai.",
        "Rescue update: weak growth is returning after shade, patience, and a lighter soil mix.",
        "Old bark, strong base, and a live auction for collectors who care about history.",
    ]
    post_types = ["repotting progress", "wiring before/after", "seasonal growth", "nursery material", "rescue project", "auction preview"]
    tags = ["repotting,maple", "juniper,wiring,auction", "ficus,indoor", "starter,elm", "rescue,progress", "pine,auction"]

    posts = []
    for index in range(18):
        plant = plants[index % len(plants)]
        post = Post(
            user_id=plant.owner_id,
            plant_id=plant.plant_id,
            title=f"{plant.title} update {index + 1}",
            caption=captions[index % len(captions)],
            post_type=post_types[index % len(post_types)],
            tags=tags[index % len(tags)],
            is_sale=plant.status in {"sale", "auction"},
            auction_enabled=plant.status == "auction",
            status="published",
            views=120 + index * 17,
            created_at=utc_now() - timedelta(hours=index * 4),
        )
        db.session.add(post)
        posts.append(post)
    db.session.flush()
    return posts


def seed_stories(users, plants, posts):
    stories = []
    for index, plant in enumerate(plants):
        post = posts[index % len(posts)]
        story = Story(
            plant_id=plant.plant_id,
            user_id=plant.owner_id,
            post_id=post.post_id,
            title=f"{plant.title} story",
            image_url=plant.primary_image.image_url,
            status="active",
            extension_count=index % 9,
            created_at=utc_now() - timedelta(days=index),
            expires_at=utc_now() + timedelta(days=7 + index),
        )
        db.session.add(story)
        stories.append(story)
    db.session.flush()
    return stories


def seed_comments(users, posts):
    comment_texts = [
        "Beautiful trunk movement.",
        "That front is much stronger now.",
        "The branch spacing feels calm.",
        "I would love to see the root work next season.",
        "This rescue is becoming special.",
        "The auction will be interesting.",
    ]
    for index in range(60):
        db.session.add(
            Comment(
                post_id=posts[index % len(posts)].post_id,
                user_id=users[(index + 2) % len(users)].user_id,
                comment=comment_texts[index % len(comment_texts)],
                created_at=utc_now() - timedelta(minutes=index * 11),
            )
        )


def seed_likes(users, posts):
    created = 0
    for post in posts:
        for user in users:
            if user.user_id == post.user_id:
                continue
            db.session.add(Like(post_id=post.post_id, user_id=user.user_id))
            created += 1
            if created == 120:
                return


def seed_watchlist(users, plants):
    pairs = [
        (users[0], plants[1]), (users[0], plants[4]), (users[0], plants[5]),
        (users[5], plants[0]), (users[5], plants[8]), (users[6], plants[1]),
        (users[6], plants[10]), (users[7], plants[4]),
    ]
    for user, plant in pairs:
        db.session.add(Watchlist(user_id=user.user_id, plant_id=plant.plant_id))


def seed_auctions_and_bids(users, plants, posts):
    auction_posts = [post for post in posts if post.plant.status == "auction"][:3]
    for index, post in enumerate(auction_posts):
        auction = Auction(
            plant_id=post.plant_id,
            post_id=post.post_id,
            seller_id=post.user_id,
            starting_bid=[12000, 18000, 28000][index],
            reserve_price=[15000, 22000, 34000][index],
            minimum_increment=500,
            buy_now_price=[25000, 32000, 52000][index],
            status="live" if index < 2 else "upcoming",
            starts_at=utc_now() - timedelta(hours=2),
            ends_at=utc_now() + timedelta(days=2 + index),
        )
        db.session.add(auction)
        db.session.flush()
        for bid_index in range(4):
            db.session.add(
                Bid(
                    auction_id=auction.auction_id,
                    user_id=users[(bid_index + index + 4) % len(users)].user_id,
                    bid_amount=auction.starting_bid + (bid_index + 1) * auction.minimum_increment,
                    created_at=utc_now() - timedelta(minutes=bid_index * 17),
                )
            )


def seed_notifications(users, plants, posts):
    test_user = users[0]
    messages = [
        ("like", "Rahul liked your tree."),
        ("bid", "₹16,000 bid placed on Cascade Juniper."),
        ("story", "Ficus Rescue story extended by 7 likes."),
        ("watch", "Mira added your maple to her watchlist."),
    ]
    for index, (kind, message) in enumerate(messages):
        db.session.add(
            Notification(
                user_id=test_user.user_id,
                actor_id=users[(index + 4) % len(users)].user_id,
                post_id=posts[index].post_id,
                plant_id=plants[index].plant_id,
                kind=kind,
                message=message,
                created_at=utc_now() - timedelta(minutes=index * 8),
            )
        )


def run():
    with app.app_context():
        reset_database()
        users = seed_users()
        plants = seed_plants(users)
        posts = seed_posts(plants)
        seed_stories(users, plants, posts)
        seed_comments(users, posts)
        seed_likes(users, posts)
        seed_watchlist(users, plants)
        seed_auctions_and_bids(users, plants, posts)
        seed_notifications(users, plants, posts)
        db.session.commit()
        print("Seed complete.")
        print("Login with username: testaccount")
        print("Password: test123")


if __name__ == "__main__":
    run()
