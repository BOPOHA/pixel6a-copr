#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check that format lookup and enumeration use the same codec limits."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text()


def function(name):
    end = source.index(name + '(')
    start = source.rfind('static ', 0, end)
    body = source.index('{', end)
    depth = 1
    end = body + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end] + '\n'


prefix = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#define V4L2_PIX_FMT_H264 1
#define V4L2_PIX_FMT_HEVC 2
#define V4L2_PIX_FMT_VP9 3
#define V4L2_PIX_FMT_VP8 6
#define MFC_FMT_STREAM 1
#define MFC_FMT_FRAME 2
#define MFC_FMT_10BIT 4
#define MFC_FMT_422 8
#define MFC_FMT_SBWC 16
#define MFC_REG_CODEC_AV1_DEC 99
#define NUM_FORMATS 6
#define mfc_ctx_err(...) ((void)0)
#define strscpy(dest, source, length) snprintf(dest, length, "%s", source)
static bool hevc, vp8, vp9;
struct mfc_fmt {unsigned int fourcc, type, codec_mode; const char *name;};
struct platform_data {bool support_10bit, support_422, support_sbwc, support_av1_dec;};
struct mfc_dev {struct platform_data *pdata;};
struct mfc_ctx {struct mfc_dev *dev;};
struct v4l2_fmtdesc {unsigned int index, pixelformat; char description[32];};
static struct mfc_fmt dec_formats[] = {
    {V4L2_PIX_FMT_H264,MFC_FMT_STREAM,0,"H264"},
    {V4L2_PIX_FMT_HEVC,MFC_FMT_STREAM,0,"HEVC"},
    {V4L2_PIX_FMT_VP9,MFC_FMT_STREAM,0,"VP9"},
    {V4L2_PIX_FMT_VP8,MFC_FMT_STREAM,0,"VP8"},
    {4,MFC_FMT_FRAME,0,"NV12"},
    {5,MFC_FMT_FRAME|MFC_FMT_10BIT,0,"P010"},
};
'''
suffix = r'''
int main(void) {
    struct platform_data pdata={0};
    struct mfc_dev dev={.pdata=&pdata};
    struct mfc_ctx ctx={.dev=&dev};
    for (int mask=0; mask<8; mask++) {
        hevc=!!(mask & 1); vp9=!!(mask & 2); vp8=!!(mask & 4);
        unsigned int expected[4]={V4L2_PIX_FMT_H264};
        unsigned int count=1;
        if (hevc) expected[count++]=V4L2_PIX_FMT_HEVC;
        if (vp9) expected[count++]=V4L2_PIX_FMT_VP9;
        if (vp8) expected[count++]=V4L2_PIX_FMT_VP8;
        for (unsigned int index=0; index<count; index++) {
            struct v4l2_fmtdesc format={.index=index};
            assert(__mfc_dec_enum_fmt(&dev,&format,MFC_FMT_STREAM)==0);
            assert(format.pixelformat==expected[index]);
            assert(__mfc_dec_find_format(&ctx,expected[index]));
        }
        struct v4l2_fmtdesc format={.index=count};
        assert(__mfc_dec_enum_fmt(&dev,&format,MFC_FMT_STREAM)==-EINVAL);
        assert(!!__mfc_dec_find_format(&ctx,V4L2_PIX_FMT_HEVC)==hevc);
        assert(!!__mfc_dec_find_format(&ctx,V4L2_PIX_FMT_VP8)==vp8);
        assert(!!__mfc_dec_find_format(&ctx,V4L2_PIX_FMT_VP9)==vp9);
        assert(!__mfc_dec_find_format(&ctx,99));
    }
    assert(__mfc_dec_find_format(&ctx,4));
    assert(!__mfc_dec_find_format(&ctx,5));
    pdata.support_10bit=true;
    assert(__mfc_dec_find_format(&ctx,5));
    puts("Codec lookup, enumeration, recovery mode, and capture limits passed.");
    return 0;
}
'''
code = ''.join(function(name) for name in (
    'mfc_stream_allowed', '__mfc_dec_find_format', '__mfc_dec_enum_fmt'))
with tempfile.TemporaryDirectory(prefix='pixel6a-mfc-formats-') as directory:
    path = Path(directory)
    (path / 'test.c').write_text(prefix + code + suffix)
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2',
                    str(path / 'test.c'), '-o', str(path / 'test')], check=True)
    subprocess.run([str(path / 'test')], check=True)
