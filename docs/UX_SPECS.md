# UX Spec: The Gathering Room

Style: warm, festive, illustrated, not a form-based app. Plain CSS + SVG + CSS animation. No UI or animation libraries.

## Routes

/auth (sign up or log in), /dashboard, /events/new (wizard), /events/:id (room), /join (claim seat), /profile (avatar)

## Dashboard

Cards: event name, room theme art, state badge, my role, seats filled (3/6), next deadline. Two groups: My events, Invited to. Big "New Secret Santa" button. Empty state with illustration.

## Create wizard (one question per screen, big type, back/next, progress dots)

1 Name + pick room (Couch Room, Dinner Table, Fireplace Circle)
2 Budget (chips 500/1000/2000/custom, INR)
3 Dates (registration deadline, dispatch deadline, exchange date)
4 Seats (stepper 4-12) then Create, land in the room.

## Room scene (/events/:id)

- SVG room by theme; seats placed around it; seat count = event.seat_count.
- Top bar: event name, budget chip, deadline chip, state badge, role.
- Seat states: EMPTY (plus sign), INVITED (dashed avatar + name), JOINED (avatar + name), WITHDRAWN (greyed).
- Tap seat opens a side panel (bottom sheet on mobile).
  - Organizer, empty seat: invite (name, email or just "share link"), copy link, WhatsApp share.
  - Organizer, other seat: name, status, resend invite, remove. Never address, wishlist or assignment.
  - My seat: tabs. Me (avatar, name, phone), Delivery and wishlist, Keep-apart, Gift.
- Stage bar at the bottom shows organizer action for the current state only: Open registration, Close, Validate, Draw, Reveal. Participants see a status line.
- Keep-apart: pick seat A, then seat B, then Mutual toggle. Draws a dashed red string between avatars. Participants only restrict their own giving.
- Draw: envelope animation on every seat; organizer sees sealed envelopes only.
- Reveal: tap my envelope, it opens with a flip animation showing recipient avatar, name, wishlist, address, budget.
- Gifting: small gift icon on each seat for gift status (organizer sees none; participants see only their own and incoming status without giver identity).
- Recovery: banner with counts (organizer), withdrawn seat greyed, affected people see updated envelope.

## Avatar

SVG parts: face shape, skin tone (6), hair style (6), hair color (8), outfit color (8), accessory (none, santa hat, glasses, scarf), expression (3). Config is JSON saved on user. Component <Avatar config size /> reused everywhere.

## Privacy (unchanged)

Frontend never receives other people's address, wishlist or assignment. Organizer never receives any pairing.
