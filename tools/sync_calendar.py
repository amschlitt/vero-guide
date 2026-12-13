"""Turn the OwnerRez calendar export (which carries Airbnb and Vrbo bookings) into availability.json.

Reads one or more iCal links from the CALENDAR_URLS environment variable
(comma separated, kept as a GitHub secret because each link carries a private
token). Writes only the booked date ranges, never guest names, phone digits or
reservation links, so the public file is safe to publish.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "availability.json"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "calendar-sync"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def ranges(ics):
    ics = re.sub(r"\r?\n[ \t]", "", ics)  # unfold long lines
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", ics, re.S):
        s = re.search(r"^DTSTART[^:]*:(\d{8})", ev, re.M)
        e = re.search(r"^DTEND[^:]*:(\d{8})", ev, re.M)
        if s and e:
            yield s.group(1), e.group(1)


def main():
    urls = [u.strip() for u in os.environ.get("CALENDAR_URLS", "").split(",") if u.strip()]
    if not urls:
        print("CALENDAR_URLS secret not set yet; nothing to sync")
        return
    today = dt.date.today().strftime("%Y%m%d")
    out = set()
    for u in urls:
        for s, e in ranges(fetch(u)):
            if e > today:
                out.add((f"{s[:4]}-{s[4:6]}-{s[6:]}", f"{e[:4]}-{e[4:6]}-{e[6:]}"))
    data = {
        "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        "source": "booking calendar export",
        "booked": sorted(out),
    }
    with open(OUT, "w") as f:
        json.dump(data, f)
    print(f"{len(out)} booked ranges written to {OUT}")


if __name__ == "__main__":
    main()
