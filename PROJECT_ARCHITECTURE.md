# Bonsai Marketplace Architecture

## Product Rule

The app is a community-first bonsai workspace. Commerce is attached to plants and stories only when it helps the collector trust the grower and the tree.

## Core Model

```mermaid
erDiagram
    USER ||--o{ PLANT : owns
    USER ||--o{ POST : writes
    USER ||--o{ COMMENT : writes
    USER ||--o{ LIKE : creates
    USER ||--o{ WATCHLIST : watches
    USER ||--o{ BID : places
    USER ||--o{ NOTIFICATION : receives

    PLANT ||--o{ PLANT_IMAGE : has
    PLANT ||--o{ POST : appears_in
    PLANT ||--o{ STORY : has
    PLANT ||--o{ AUCTION : may_have
    PLANT ||--o{ WATCHLIST : watched_by

    POST ||--o{ COMMENT : has
    POST ||--o{ LIKE : has
    POST ||--o{ AUCTION : may_start
    POST ||--o| STORY : may_create

    AUCTION ||--o{ BID : receives
```

## Component Rule

There should be one implementation for each repeated UI object:

- `PlantCard`: feed, watchlist, profile, marketplace, auctions
- `ImageCarousel`: plant/post image browsing
- `CommentDrawer`: post comments and comment form
- `AuctionBadge`: auction/live/sold/reserve states
- `BidChip`: current bid, starting bid, reserve state
- `StoryBubble`: active progress and rescue stories
- `LeftRail`: permanent workspace navigation
- `PostComposer`: compact feed composer and full create form

## Development Data

Use `python seed.py` from the project folder to rebuild a clean dev dataset.

Seed login:

- Username: `testaccount`
- Password: `test123`
