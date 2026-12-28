"""Create two fictional cash flow statements for local CLI testing."""
import json
from .claim_extract import extract
from .experiment import digest


def demo():
    pages = [
        ["经营活动产生的现金流量净额同比增加，主要系购买商品、接受劳务支付的现金减少所致。"],
        ["合并现金流量表", "单位：元", "项目 2030年 2029年",
         "经营活动现金流入小计 900.00 850.00", "购买商品、接受劳务支付的现金 500.00 470.00",
         "经营活动现金流出小计 600.00 590.00", "经营活动产生的现金流量净额 300.00 260.00",
         "母公司现金流量表", "购买商品、接受劳务支付的现金 200.00 250.00"]]
    return [dict(r, published="2031-03-20") for r in extract(pages, "Demo Factory", 2030, digest(pages))]


if __name__ == "__main__":
    print(json.dumps(demo(), ensure_ascii=False, indent=2))
