#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the RTC calendar and alarm functions with simulated registers."""
from pathlib import Path
import subprocess
import tempfile

source = Path(__file__).with_name('pixel6a_rtc.c').read_text()


def function(name):
    start = source.index('static ', source.index(name + '(') - 20)
    body = source.index('{', start)
    depth = 1
    end = body + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end] + '\n'


prefix = r'''
#define _GNU_SOURCE
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <errno.h>
#include <stdio.h>
typedef uint8_t u8;
#define BIT(n) (1U << (n))
#define __ffs(value) __builtin_ctz(value)
#define RTC_UPDATE 1
#define RTC_ALARM0 13
#define RTC_COMPARE BIT(7)
#define RTC_ALARM_UPDATE BIT(4)
#define RTC_WRITE_UPDATE (BIT(1) | BIT(4))
struct rtc_time {
    int tm_sec, tm_min, tm_hour, tm_mday, tm_mon, tm_year;
    int tm_wday, tm_yday, tm_isdst;
};
static int rtc_valid_tm(struct rtc_time *value) {
    static const int days[] = {31,28,31,30,31,30,31,31,30,31,30,31};
    if (value->tm_mon < 0 || value->tm_mon > 11 || value->tm_year < 70)
        return -EINVAL;
    int year = value->tm_year + 1900;
    int leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    return value->tm_sec < 0 || value->tm_sec > 59 ||
        value->tm_min < 0 || value->tm_min > 59 ||
        value->tm_hour < 0 || value->tm_hour > 23 ||
        value->tm_mday < 1 || value->tm_mday > days[value->tm_mon] +
        (value->tm_mon == 1 && leap) ? -EINVAL : 0;
}
static time_t rtc_tm_to_time64(struct rtc_time *value) {
    struct tm tm = {.tm_sec=value->tm_sec, .tm_min=value->tm_min,
        .tm_hour=value->tm_hour, .tm_mday=value->tm_mday,
        .tm_mon=value->tm_mon, .tm_year=value->tm_year};
    return timegm(&tm);
}
static void rtc_time64_to_tm(time_t epoch, struct rtc_time *value) {
    struct tm tm;
    gmtime_r(&epoch, &tm);
    *value = (struct rtc_time){tm.tm_sec,tm.tm_min,tm.tm_hour,tm.tm_mday,
        tm.tm_mon,tm.tm_year,tm.tm_wday,tm.tm_yday,tm.tm_isdst};
}
static int rtc_year_days(int day, int month, int year) {
    struct rtc_time value = {.tm_mday=day,.tm_mon=month,.tm_year=year-1900};
    rtc_time64_to_tm(rtc_tm_to_time64(&value), &value);
    return value.tm_yday;
}
struct regmap { u8 data[32]; };
struct pixel6a_rtc { struct regmap *map; };
static int operations, fail_at, writes, polls;
static bool stuck, corrupt;
static int operation(void) { return ++operations == fail_at ? -EIO : 0; }
static int regmap_read(struct regmap *map, unsigned int reg, unsigned int *value) {
    if (operation()) return -EIO;
    if (reg == RTC_UPDATE && polls++ && !stuck)
        map->data[reg] &= ~RTC_WRITE_UPDATE;
    *value = map->data[reg];
    return 0;
}
static int regmap_write(struct regmap *map, unsigned int reg, unsigned int value) {
    if (operation()) return -EIO;
    writes++;
    map->data[reg] = value;
    return 0;
}
static int regmap_bulk_write(struct regmap *map, unsigned int reg,
                             const u8 *data, unsigned int count) {
    assert(reg == RTC_ALARM0 && count == 7);
    if (operation()) return -EIO;
    writes++;
    memcpy(map->data + reg, data, count);
    return 0;
}
static int regmap_read_bypassed(struct regmap *map, unsigned int reg,
                               unsigned int *value) {
    assert(reg >= RTC_ALARM0 && reg <= RTC_ALARM0 + 6);
    if (operation()) return -EIO;
    *value = map->data[reg] ^ (corrupt && reg == RTC_ALARM0);
    return 0;
}
static void usleep_range(int minimum, int maximum) {
    assert(minimum <= maximum && maximum <= 1100);
}
static void setup(struct regmap *map) {
    memset(map, 0, sizeof(*map));
    operations=0; fail_at=-1; writes=0; polls=0; stuck=false; corrupt=false;
}
'''
suffix = r'''
int main(void) {
    struct regmap map;
    struct pixel6a_rtc ctx = {.map=&map};
    struct rtc_time value = {.tm_sec=59,.tm_min=58,.tm_hour=23,
        .tm_mday=29,.tm_mon=1,.tm_year=124,.tm_wday=99};
    struct rtc_time actual;
    u8 data[7];
    assert(encode_alarm(&value, data) == 0);
    assert(data[2] == (23 | BIT(6)) && data[3] == BIT(4));
    assert(decode_time(2, data, &actual) == 0 && actual.tm_wday == 4);
    for (int weekday=0; weekday<7; weekday++) {
        data[3]=BIT(weekday);
        assert(decode_time(2, data, &actual) == 0 && actual.tm_wday == weekday);
    }
    data[3]=3;
    assert(decode_time(2, data, &actual) == -EINVAL);
    data[3]=0;
    assert(decode_time(2, data, &actual) == -EINVAL);
    value.tm_year=125;
    assert(encode_alarm(&value, data) == -EINVAL);
    value.tm_mday=1; value.tm_year=99;
    assert(encode_alarm(&value, data) == -EINVAL);
    value.tm_year=228;
    assert(encode_alarm(&value, data) == -EINVAL);
    value.tm_year=227; value.tm_mon=11; value.tm_mday=31;
    assert(encode_alarm(&value, data) == 0);
    u8 original[7]; memcpy(original,data,7);
    set_compare(data, true);
    for (int index=0; index<7; index++)
        assert(!!(data[index] & RTC_COMPARE) == (index != 3));
    set_compare(data, false);
    assert(memcmp(data,original,7) == 0);
    setup(&map);
    assert(commit_alarm(&ctx,data) == 0 && writes == 3);
    int count=operations;
    for (int failure=1; failure<=count; failure++) {
        setup(&map); fail_at=failure;
        assert(commit_alarm(&ctx,data) == -EIO);
    }
    setup(&map); map.data[RTC_UPDATE]=BIT(1);
    assert(commit_alarm(&ctx,data) == -EBUSY && writes == 0);
    setup(&map); map.data[RTC_UPDATE]=BIT(4);
    assert(commit_alarm(&ctx,data) == -EBUSY && writes == 0);
    setup(&map); stuck=true;
    assert(commit_alarm(&ctx,data) == -ETIMEDOUT && polls == 21);
    setup(&map); corrupt=true;
    assert(commit_alarm(&ctx,data) == -EIO);
    puts("RTC calendar, compare bits, hardware readback, and all alarm I/O failures passed.");
    return 0;
}
'''
functions = ''.join(function(name) for name in (
    'decode_time', 'read_alarm_bytes', 'commit_alarm', 'set_compare', 'encode_alarm'))
with tempfile.TemporaryDirectory(prefix='pixel6a-rtc-test-') as directory:
    path = Path(directory)
    (path / 'test.c').write_text(prefix + functions + suffix)
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2',
                    str(path / 'test.c'), '-o', str(path / 'test')], check=True)
    subprocess.run([str(path / 'test')], check=True)
