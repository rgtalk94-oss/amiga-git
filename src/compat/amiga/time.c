#include <time.h>

struct tm *amiga_gmtime_r(const time_t *timep, struct tm *result);
struct tm *amiga_localtime_r(const time_t *timep, struct tm *result);
time_t amiga_mktime(struct tm *tm);

static long long days_from_civil(long long y, unsigned m, unsigned d)
{
	long long era;
	unsigned yoe, doy, doe;

	y -= m <= 2;
	era = (y >= 0 ? y : y - 399) / 400;
	yoe = (unsigned)(y - era * 400);
	doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
	doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
	return era * 146097 + (long long)doe - 719468;
}

/* ixemul's timezone code hangs on AmigaOS 3; Git timestamps are kept in UTC. */
struct tm *amiga_gmtime_r(const time_t *timep, struct tm *result)
{
	long long t = *timep, days, era, y;
	long secs;
	unsigned doe, yoe, doy, mp;

	days = t / 86400;
	secs = (long)(t % 86400);
	if (secs < 0) {
		secs += 86400;
		days--;
	}
	result->tm_hour = secs / 3600;
	result->tm_min = secs / 60 % 60;
	result->tm_sec = secs % 60;
	result->tm_wday = (int)((days % 7 + 11) % 7);

	days += 719468;
	era = (days >= 0 ? days : days - 146096) / 146097;
	doe = (unsigned)(days - era * 146097);
	yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
	y = (long long)yoe + era * 400;
	doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
	mp = (5 * doy + 2) / 153;
	result->tm_mday = doy - (153 * mp + 2) / 5 + 1;
	result->tm_mon = mp < 10 ? mp + 2 : mp - 10;
	y += result->tm_mon <= 1;
	result->tm_year = (int)(y - 1900);
	result->tm_yday = (int)(days_from_civil(y, result->tm_mon + 1, result->tm_mday) -
				days_from_civil(y, 1, 1));
	result->tm_isdst = 0;
	return result;
}

struct tm *amiga_localtime_r(const time_t *timep, struct tm *result)
{
	return amiga_gmtime_r(timep, result);
}

time_t amiga_mktime(struct tm *tm)
{
	long long year = tm->tm_year + 1900LL;
	long long mon = tm->tm_mon;
	long long t;
	time_t result;

	year += mon / 12;
	mon %= 12;
	if (mon < 0) {
		mon += 12;
		year--;
	}
	t = days_from_civil(year, (unsigned)mon + 1, 1) + tm->tm_mday - 1;
	t = t * 86400 + tm->tm_hour * 3600LL + tm->tm_min * 60LL + tm->tm_sec;
	result = (time_t)t;
	amiga_gmtime_r(&result, tm);
	return result;
}
