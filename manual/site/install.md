---
title: Install
emoji: 📦
sidebar_position: 1
---
Bibleit runs on a website of your own, not on ours. This page is for the person who looks after the server of that website, because the commands below are typed there. If somebody else does that for you, send them this page.

## What you need

- **A website that runs Frappe.** Frappe is the free software that Bibleit is made with. You need version 16.50 or later. On a website that people already use, take 16.55 or later: before that, a page can show an error when many people sign in at the same moment.
- **Nothing else.** Bibleit needs no other app, no outside account and no key.

## Put Bibleit on your website

In each command, write the address of your website in place of `church.example.org`. With [Pilot](https://github.com/frappe/pilot), also write the name of your bench in place of `church`.

1. Make a backup of your website.
2. Get Bibleit onto the server. With Pilot, type `pilot -b church get-app https://github.com/IBToolsDev/bibleit`. Without Pilot, type `bench get-app https://github.com/IBToolsDev/bibleit`.
3. Add it to your website. With Pilot, type `pilot -b church frappe --site church.example.org install-app bibleit`. Without Pilot, type `bench --site church.example.org install-app bibleit`.

The people of your church still open the same page as before when they sign in. If your website shows them a menu then, it has one new line, **Bibleit**. It leads to `/read`, which is not there yet.

## Look around

1. Sign in with an account that manages the website. In Frappe, that is a **System Manager**.
2. Open `/desk/bibleit` on your website, such as `https://church.example.org/desk/bibleit`. Keep this address: when Bibleit is the only app on the website, `/desk` alone takes you to `/read`.

On the left you find:

| Page | What it's for |
| --- | --- |
| **Home** | The first page, with shortcuts to the app, the Bibles and the settings. |
| **Manual** | Opens this manual in a new tab. |
| **Bibles** | The Bibles that people can read on your website. You can't add one yet, so the list is empty. |
| **Settings** | The choices for the whole website. |
| **Open the app** | Goes to `/read`, where people will read the Bible. That page is not there yet, so for now you see that it was not found. |

**Settings** has two choices so far. **Bible for New Readers** is the Bible that opens for somebody who reads on your website for the first time. You can choose one as soon as your website has Bibles.

The other one is **List in Search Engines**. While it is off, Bibleit asks search engines such as Google to list none of its pages. Leave it off until people can read the Bible on your website.

## Take Bibleit off your website

:::danger[Everything in Bibleit is deleted]
This deletes what Bibleit keeps on that website, for everyone who uses it. The rest of your website stays as it is.
:::

1. Make a backup of your website, and keep a copy of it on another computer.
2. With Pilot, type `pilot -b church frappe --site church.example.org uninstall-app bibleit`. Without Pilot, type `bench --site church.example.org uninstall-app bibleit`.
3. Answer `y` when it asks whether you are sure.
