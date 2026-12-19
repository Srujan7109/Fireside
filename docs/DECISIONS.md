# Decisions (locked)

1. Assignment privacy: organizer-blind.
2. Onboarding: hybrid (organizer account, participants via expiring invite tokens).
3. Restrictions: organizer-defined + participant-submitted, validated.
4. Participants can edit details until registration closes.
5. Recovery: minimum-change, organizer approval required.
6. Delivery tracking: manual for hackathon.
7. Local first (in-memory), then AWS via adapters.
8. Onboarding v2: all users have accounts (name, email, phone), passwordless email OTP login. Email and phone unique. Replaces decision 2.
9. Invite link only claims a seat; one account holds at most one seat per event.
10. Event is a "room" with seats (4-12). Organizer also takes a seat.
11. Avatars: 2D SVG config stored on the user profile.
