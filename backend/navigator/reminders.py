"""Export only a complete date explicitly written in a user-reviewed document action.
A calendar reminder is not a calculated legal deadline or an appointment booking.
"""
from datetime import date, datetime, timedelta, timezone
import re

MONTHS = {name:i for i,name in enumerate('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split(),1)}


def written_date(text: str) -> date | None:
    text = text.strip().casefold()
    iso = re.fullmatch(r'\d{4}-\d{2}-\d{2}',text)
    numeric = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})',text)
    italian = re.fullmatch(r'(\d{1,2})\s+([a-z]+)\s+(\d{4})',text)
    try:
        if iso:
            return date.fromisoformat(text)
        if numeric:
            day,month,year=map(int,numeric.groups())
            # Without locale confirmation, do not interpret ambiguous numeric dates.
            if day<=12 and day!=month:
                return None
            return date(year,month,day)
        if italian and italian[2] in MONTHS:
            return date(int(italian[3]),MONTHS[italian[2]],int(italian[1]))
    except ValueError:
        return None
    return None


def escape(text):
    return text.replace('\\','\\\\').replace('\r\n','\n').replace('\r','\n').replace('\n','\\n').replace(';','\\;').replace(',','\\,')


def fold(line):
    chunks=[]; part=''
    for char in line:
        if len((part+char).encode('utf-8'))>75:
            chunks.append(part);part=' '
        part+=char
    chunks.append(part)
    return '\r\n'.join(chunks)


def calendar_file(case_id, proposal, day):
    lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Pratica//Reviewed document reminder//EN','CALSCALE:GREGORIAN','BEGIN:VEVENT',f'UID:{case_id}-{proposal["id"]}@pratica.local','DTSTAMP:'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'),'DTSTART;VALUE=DATE:'+day.strftime('%Y%m%d'),'DTEND;VALUE=DATE:'+(day+timedelta(days=1)).strftime('%Y%m%d'),'SUMMARY:'+escape('Review: '+proposal['instruction']),'DESCRIPTION:'+escape(f'Date as written: {proposal["date_as_written"]}. Page {proposal["page"]}. User-reviewed document reminder only; confirm actual deadline or appointment with the competent authority.'),'END:VEVENT','END:VCALENDAR']
    return '\r\n'.join(fold(line) for line in lines)+'\r\n'
