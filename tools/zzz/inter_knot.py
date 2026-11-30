import dataclasses
import textwrap

from ..context import Context


@dataclasses.dataclass
class InterKnot:
    """绳网帖子。TODO: 结构化、完成 ZZZ BWiki 补充后改为模板"""

    def run(self, ctx: Context):
        for post in ctx.zzz().inter_knot_config.all():
            print("#" * 80)
            print(f"\x1b[1m{post.title}\x1b[m", end=" ")
            print("<!--", post.id, end=" ")
            if post.image != "":
                print("PostImg:", post.image, end=" ")
            print("-->")
            print(textwrap.indent(post.text, "  "))
            print()
            for comment in post.comments():
                print(f"  - \x1b[1m{comment.commentator}\x1b[m:", comment.text)
            if post.replies is not None:
                if post.replies[1] == "":
                    print("  回复:", post.replies[0])
                    comments = post.follow_up()
                    if comments is None:
                        continue
                    for comment in comments[0]:
                        print(f"  - \x1b[1m{comment.commentator}\x1b[m:", comment.text)
                elif post.same_follow_up:
                    comments = post.follow_up()
                    print("  回复 1:", post.replies[0])
                    print("  回复 2:", post.replies[1])
                    if comments is None:
                        continue
                    for comment in comments[0]:
                        print(f"  - \x1b[1m{comment.commentator}\x1b[m:", comment.text)
                else:
                    comments = post.follow_up()
                    print("  回复 1:", post.replies[0])
                    if comments is not None:
                        for comment in comments[0]:
                            print(f"    - \x1b[1m{comment.commentator}\x1b[m:", comment.text)
                    print("  回复 2:", post.replies[1])
                    if comments is not None:
                        for comment in comments[1]:
                            print(f"    - \x1b[1m{comment.commentator}\x1b[m:", comment.text)
