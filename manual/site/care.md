---
title: Look After the Website
emoji: 🧰
sidebar_position: 5
---
Bibleit needs little care. This page has the few things that are good to know before somebody asks.

## How long people stay signed in

Frappe signs a person out after a week in which they did not open your website. Their notes and plans stay in their account, and what was not sent yet waits on the phone until they sign in again. Still, it is one more password to look for on a Sunday morning.

1. Open `/desk/system-settings` on your website.
2. On the tab **Login**, write `720:00` into **Session Expiry (idle timeout)**. That is 30 days.
3. Tap **Save**.

This counts for the whole website and not only for Bibleit. Where people work with gifts or addresses on it, a shorter time is safer.

## When a whole class signs in at once

People can sign in with a link that comes by email. Frappe sends at most five such links an hour to one internet address, and everybody on the WiFi of your church has the same one. Before you start with a class, open `/desk/system-settings`, and on the tab **App** write a larger number, such as `60`, into **Rate limit for email link login**.

## Make backups

Notes, plans, memory verses and groups are in the database of your website, so they are in every backup of it. Keep one on another computer.

After you restore a backup, people need to do nothing. Each phone sends the notes, ticks and memory verses again that it still has and the backup does not. Ticks in a group can be missing afterwards, and what a leader changed after the backup is lost, so tell the leaders to look at their readings and their verses.

## When somebody wants their data, or wants to go

- **A copy of it:** send them to `/request-data` on your website. Frappe sends them a file by email with their notes, plans and memory verses. Your website has to be able to send email for this.
- **Delete it:** send them to `/request-to-delete-data`, or delete their user yourself. Their notes, plans, memory verses and places in groups go too. A plan that you offer to everyone, or that somebody else follows, stays without their name. When the last leader of a group goes, the group goes.

Older backups still have all of it until you delete them.

## Who can read what people write

The people who manage your website do not find the notes of others in its pages, and Bibleit refuses to put them into a report or an email. But whoever has the password of the user **Administrator**, or can open the database or a backup, can read them. The log of the web server can also show which chapters somebody opened. So give few people access to the server, and tell your church who they are.
