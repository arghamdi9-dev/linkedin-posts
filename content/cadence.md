# Posting cadence (updated 2026-12-22, Abdulrahman's request)

## Posts
- THREE LinkedIn posts per week (Sunday–Saturday), not one per day.
- Days and times must look human, not automated: no fixed weekdays and no fixed hours.
  - Pick 3 different days each week, at least one day apart, and don't repeat last week's day pattern.
  - Pick irregular times, never :00 or :30, and vary them week to week, within these windows
    (Riyadh): morning 08:10–10:50, afternoon 13:10–17:40, evening 19:20–22:40. Use each window at
    most twice a week. Ramadan windows: 10:40–12:20, 14:50–16:20, 21:40–23:20.
  - Example week: Mon 08:47, Wed 16:12, Sat 21:26. The next week: Sun 19:53, Tue 10:18, Thu 14:36.
- All three posts carry an image. Text-only posts only when he asks.
- Occasions: Saudi national days, Ramadan/Eid and major events get a post ON their day (occasion layout,
  always with an image) and replace one of the week's three. Awareness days only when strongly related
  to FM/operations, and then they also replace one of the three.
- Captions: <= 279 characters incl. hashtags (count in code), 2-3 Arabic lines, one English takeaway
  line, Arabic + English hashtags; end with a short question when it fits. One idea per post,
  no invented statistics.
- Before planning a week, list LinkedIn posts already scheduled in the window (Publora list_posts) and
  never put two posts on one day.
- Publora drafts are never published by the weekly task. The four drafts from 2026-12-22/24/25/26
  were pulled when the pace changed; their topics went back to topics.md.

## Designs (tools/build.py; examples in designs/examples/)
- Five series layouts, each with its own colour theme: cards (olive), steps (terracotta),
  compare (night), kpi (teal), chart (slate). Plus occasion (olive/green) for occasions.
- Never use the same layout in two consecutive image posts; across a month use all five.
- About one post in three should be an indicator image (kpi gauge or chart). Numbers in them are worked
  examples or illustrative data, and the caption chip must say so ("مثال توضيحي" / "بيانات توضيحية").
- Pick the layout that fits the topic: a process -> steps; "A or B" -> compare; a KPI with a formula
  -> kpi; a trend or split over time -> chart; 4 parallel points -> cards.

## Replies to FM/ops voices (from 2026-12-22)
- He wants replies on posts by individual people on LinkedIn who write about facility management or
  operations ("just reply to them"). Finding posts needs LinkedIn in the built-in browser on his
  computer: Publora can post a comment (linkedin_create_comment, postedId urn:li:activity:<id from the
  post URL>) but cannot search or read other people's posts, and LinkedIn blocks reading from the cloud.
- Reply rules: same language as the post; 1-3 sentences; agree and add one practical point; no empty
  praise, links, hashtags or self-promotion; never claim a personal experience or a number he hasn't
  given; never mention AI. Skip job ads, promotions, politics and anything controversial.
- After replying, tell him who, the post link and the reply text; he can ask to delete any reply.

## Approval
- Since 2026-12-16 the weekly task has STANDING approval: it schedules the week's LinkedIn posts itself
  and then sends Abdulrahman a summary with the images; he can ask to change or cancel any post before it runs.

## Performance note (as of 2026-12-16, 7 posts — small sample)
- Series infographics (cards layout): ~180-235 impressions each.
- Awareness-day occasion posts and text-only posts: ~35-50 impressions each.
- Time of day made little visible difference (09:00 and 21:00 posts performed alike).
- So: keep image posts as the core.
