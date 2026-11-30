import asyncio
import dataclasses
import datetime
import difflib
import io
import itertools
import logging
import pathlib
import re
import zoneinfo

import aiofiles
import aiofiles.os

import gsz.bbs
import gsz.bbs.bilibili

from .context import Context

MIYOUSHE_SR_OFFICIAL = 288909600
BILIBILI_SR_OFFICIAL = 1340190821
BILIBILI_SR_POM_POM = 508103429
BILIBILI_SR_WUBBABOO = 3493120220071960
VIDEO_KEYWORDS = [
    "动画短片",
    "千星纪游PV",
    "黄金史诗PV",
    "角色PV",
    "角色前瞻",
    "走近星穹",
    "星穹美学速递",
    "星旅一瞬",
    "版本PV",
    "前瞻特别节目",
    "EP",
    "夜间车厢",
    "虚一直构",
    "浮光映影",
    "参展视频",
    "OP",
    "PV",
]
IMAGE_KEYWORDS = ["星旅留影", "帕姆展览馆 | 光锥故事", "帕姆展览馆 | 表情包", "帕姆展览馆"]
TRIM_CATEGORY = re.compile(r"^[^|丨]+[\|丨]\s*")
DIRECTORY = pathlib.Path("崩坏：星穹铁道媒体")


async def download():
    await aiofiles.os.makedirs(DIRECTORY, exist_ok=True)
    async with gsz.bbs.bilibili.Client() as client:
        videos = itertools.chain(
            [video async for video in client.space(BILIBILI_SR_OFFICIAL).search()],
            [video async for video in client.space(BILIBILI_SR_POM_POM).search()],
            [video async for video in client.space(BILIBILI_SR_WUBBABOO).search()],
        )
    video_titles_revmap = {video.title.removeprefix("《崩坏：星穹铁道》"): video for video in videos}
    video_titles = list(video_titles_revmap.keys())
    streams = {keyword: io.BytesIO() for keyword in itertools.chain(VIDEO_KEYWORDS, IMAGE_KEYWORDS, ("未分类",))}
    async with gsz.bbs.Client() as client:
        async for post in client.user_post_list(MIYOUSHE_SR_OFFICIAL):
            # subject 偶尔会多敲空格，需要把空格都去掉再比较
            subject = post.subject.strip().replace("\xa0", "").removeprefix("《崩坏：星穹铁道》")
            video_covers = [content.video_cover for content in post.structured_content()]
            if any(video_covers):  # 有视频
                category = next((keyword for keyword in VIDEO_KEYWORDS if keyword in subject), "未分类")
                description = "".join(filter(None, (content.text for content in post.structured_content())))
                description = description.strip().replace("\n", "<br />")
                # 通过最长公共子序列来判断视频是否匹配
                video_title = difflib.get_close_matches(subject, video_titles)
                if len(video_title) == 0:
                    logging.warning("%s not found on bilibili", subject)
                video = video_titles_revmap[video_title[0]] if len(video_title) != 0 else None
                title = video.title if video is not None else post.subject
                title = title.replace("|", "")
                bvid = str(video.bvid) if video is not None else ""
                stream = streams[category]
                _ = stream.write("{{视频|标题=".encode())
                _ = stream.write(title.encode())
                _ = stream.write(f"|BV号={bvid}|简介={description}".encode())
                _ = stream.write("|角色=}}".encode())
                _ = stream.write(f"\n<!-- https://www.miyoushe.com/sr/article/{post.id} -->".encode())
                if video is not None:
                    _ = stream.write(f"\n<!-- https://www.bilibili.com/video/{bvid} -->".encode())
                _ = stream.writelines(f"\n<!-- 米封面 {cover} -->".encode() for cover in video_covers if cover)
                if video is not None:
                    _ = stream.write(f"\n<!-- 哔封面 {video.cover} -->".encode())
                _ = stream.write(b"\n\n")
                continue
            category = next((keyword for keyword in IMAGE_KEYWORDS if keyword in subject), None)
            if category is not None:  # 角色贺图
                stream = streams[category]
                _ = stream.write(f"<!-- https://www.miyoushe.com/sr/article/{post.id} -->\n".encode())
                _ = stream.write(f"'''{TRIM_CATEGORY.sub('', subject)}'''\n".encode())
                structured_texts = (
                    content.text.strip() for content in post.structured_content() if content.text is not None
                )
                _ = stream.write("<br />\n".join(structured_texts).encode())
                for content in post.structured_content():
                    if content.image is not None:
                        _ = stream.write(f"\n[[文件:<!-- {content.image} -->|500px]]".encode())
                _ = stream.write(b"\n\n")
    # 整合信息，判断是否和旧文件相同，如不同则备份旧文件后写入
    localtz = zoneinfo.ZoneInfo("localtime")
    for category, stream in streams.items():
        file_path = DIRECTORY / re.sub(r"\W", "", category)
        if await aiofiles.os.path.exists(file_path):
            size = await aiofiles.os.path.getsize(file_path)
            # 文件长度是单调递增的，因为媒体只会越来越多（除非崩铁删视频），所以可以用长度判断
            if len(stream.getvalue()) == size:
                continue
            ctime = await aiofiles.os.path.getctime(file_path)
            cdate = datetime.datetime.fromtimestamp(ctime, tz=localtz).date()
            await aiofiles.os.replace(file_path, f"{file_path}-{cdate}")
        async with aiofiles.open(file_path, "wb") as file:
            _ = await file.write(stream.getvalue())


@dataclasses.dataclass
class SocialMedia:
    """下载星穹铁道米游社与 B 站官方账号的视频、图片列表，不需要 --base"""

    def run(self, _ctx: Context):
        asyncio.run(download())
