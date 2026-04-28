import json, time, random, hashlib
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]

PRODUCT_TEMPLATES = [
    {
        "category": "手机",
        "brand": "Apple",
        "title_tpl": "Apple iPhone {model} {storage}GB {color} 支持移动联通电信5G",
        "models": [
            ("16 Pro Max", [256, 512, 1024], ["沙漠色钛金属", "原色钛金属", "白色钛金属"], 9999),
            ("16 Pro", [128, 256, 512], ["沙漠色钛金属", "原色钛金属", "黑色钛金属"], 7999),
            ("16 Plus", [128, 256], ["蓝色", "粉色", "绿色"], 6999),
            ("16", [128, 256, 512], ["蓝色", "绿色", "粉色"], 5999),
            ("15 Pro Max", [256, 512], ["原色钛金属", "蓝色钛金属", "白色钛金属"], 8999),
            ("15 Pro", [128, 256], ["原色钛金属", "黑色钛金属"], 6999),
            ("15", [128, 256], ["蓝色", "黄色", "绿色"], 4999),
            ("14", [128, 256], ["午夜色", "星光色", "蓝色"], 3999),
            ("SE 3", [64, 128], ["午夜色", "星光色", "红色"], 3499),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|摄像头:{camera}|存储:{storage}GB|电池:{battery}|系统:iOS",
        "detail_tpl": "Apple iPhone {model} 采用全新设计，搭载 {cpu} 芯片，配备 {camera} 摄像头系统，支持面容ID识别。超视网膜XDR显示屏带来沉浸式视觉体验。支持5G蜂窝网络连接。",
    },
    {
        "category": "手机",
        "brand": "华为",
        "title_tpl": "华为 {model} {color} {storage}GB 鸿蒙智能手机",
        "models": [
            ("Pura 70 Ultra", [512, 1024], ["星芒黑", "星芒白", "褐色"], 9999),
            ("Pura 70 Pro+", [512], ["魅影黑", "光织银", "弦乐白"], 7999),
            ("Pura 70 Pro", [256, 512], ["雪域白", "罗兰紫", "羽砂黑"], 6499),
            ("Pura 70", [256, 512], ["羽砂黑", "雪域白", "樱语白"], 5499),
            ("Mate 60 Pro+", [512, 1024], ["宣白", "砚黑"], 8999),
            ("Mate 60 Pro", [256, 512], ["雅丹黑", "白沙银", "雅川青"], 6999),
            ("Mate 60", [256, 512], ["白沙银", "雅丹黑", "南糯紫"], 5499),
            ("Nova 12 Ultra", [512], ["烟盒灰", "曜金黑"], 4699),
            ("Nova 12 Pro", [256, 512], ["曜金黑", "樱语白", "12号色"], 3999),
            ("Nova 12", [256], ["樱语白", "曜金黑"], 2999),
            ("畅享 70 Pro", [128, 256], ["雪域白", "翡冷翠", "曜金黑"], 1799),
            ("畅享 60X", [128, 256], ["鎏金黑", "雪域白", "翡冷翠"], 1799),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|摄像头:{camera}|存储:{storage}GB|电池:{battery}|系统:鸿蒙OS",
        "detail_tpl": "华为 {model} 搭载 {cpu} 处理器，配备 {camera} 超感知影像系统，HarmonyOS 智慧体验。超可靠玄武架构，耐摔抗刮。",
    },
    {
        "category": "手机",
        "brand": "小米",
        "title_tpl": "小米 {model} {color} {storage}GB 5G智能手机",
        "models": [
            ("14 Ultra", [256, 512], ["白色", "黑色", "钛金属"], 6999),
            ("14 Pro", [256, 512], ["岩石青", "黑色", "白色"], 4999),
            ("14", [256, 512], ["黑色", "白色", "雪山粉"], 3999),
            ("13 Ultra", [256, 512], ["黑色", "绿色"], 5999),
            ("13 Pro", [256, 512], ["陶瓷黑", "陶瓷白", "旷野绿"], 4999),
            ("13", [128, 256], ["黑色", "白色", "远山蓝"], 3999),
            ("Redmi K70 Pro", [256, 512], ["晴雪", "墨羽", "浅茗绿"], 3299),
            ("Redmi K70", [256, 512], ["浅茗绿", "晴雪", "墨羽"], 2499),
            ("Redmi Note 13 Pro+", [256, 512], ["子夜黑", "镜瓷白", "星沙白"], 1999),
            ("Redmi Note 13 Pro", [128, 256], ["星沙白", "子夜黑", "浅梦蓝"], 1699),
            ("Redmi Note 13", [128, 256], ["星沙白", "子夜黑"], 1199),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|摄像头:{camera}|存储:{storage}GB|电池:{battery}|系统:澎湃OS",
        "detail_tpl": "小米 {model} 搭载 {cpu} 旗舰芯片，采用 {screen} 专业护眼屏，配备 {camera} 徕卡光学镜头，支持67W快充。",
    },
    {
        "category": "手机",
        "brand": "OPPO",
        "title_tpl": "OPPO {model} {color} {storage}GB 5G拍照手机",
        "models": [
            ("Find X7 Ultra", [256, 512], ["海阔天空", "大漠银月", "松涛暮色"], 5999),
            ("Find X7", [256, 512], ["海阔天空", "烟云紫", "星空黑"], 4299),
            ("Find N3 Flip", [256, 512], ["月光黑", "流金", "薄雾紫"], 6799),
            ("Reno11 Pro", [256, 512], ["月光宝石", "萤石青", "曜石黑"], 3499),
            ("Reno11", [256], ["萤石青", "月光宝石", "曜石黑"], 2699),
            ("K11", [128, 256], ["冰川蓝", "月影灰", "曜石黑"], 1899),
            ("A2 Pro", [256, 512], ["浩瀚黑", "暮云紫", "碧波青"], 1999),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|摄像头:{camera}|存储:{storage}GB|电池:{battery}|系统:ColorOS",
        "detail_tpl": "OPPO {model} 搭载 {cpu} 处理器，配备 {camera} 超光影影像系统，支持超级闪充。超轻薄机身设计。",
    },
    {
        "category": "手机",
        "brand": "vivo",
        "title_tpl": "vivo {model} {color} {storage}GB 5G智能手机",
        "models": [
            ("X100 Pro", [256, 512], ["星迹蓝", "落日橙", "白月光"], 4999),
            ("X100", [256, 512], ["落日橙", "星迹蓝", "白月光"], 3999),
            ("X90 Pro+", [256, 512], ["华夏红", "原黑"], 6499),
            ("S18 Pro", [256, 512], ["花似锦", "青澈", "玄黑"], 3199),
            ("S18", [256], ["花似锦", "青澈", "玄黑"], 2299),
            ("iQOO 12 Pro", [256, 512], ["燃途", "传奇版", "赛道版"], 4999),
            ("iQOO 12", [256, 512], ["传奇版", "燃途", "赛道版"], 3999),
            ("iQOO Neo9 Pro", [256, 512], ["红白魂", "航海蓝", "格斗黑"], 2999),
            ("iQOO Z9", [128, 256], ["山野青", "星芒白", "曜夜黑"], 1499),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|摄像头:{camera}|存储:{storage}GB|电池:{battery}|系统:OriginOS",
        "detail_tpl": "vivo {model} 搭载 {cpu} 芯片，配备 {camera} 蔡司影像系统，超薄设计，大容量电池持久续航。",
    },
    {
        "category": "平板",
        "brand": "Apple",
        "title_tpl": "Apple iPad {model} {storage}GB {color} 平板电脑",
        "models": [
            ("Pro 12.9 M2", [128, 256, 512], ["深空灰", "银色"], 9299),
            ("Pro 11 M2", [128, 256], ["深空灰", "银色"], 6799),
            ("Air 5 M1", [64, 256], ["深空灰", "粉色", "紫色", "蓝色"], 4399),
            ("10代", [64, 256], ["银色", "蓝色", "粉色", "黄色"], 3599),
            ("mini 6", [64, 256], ["深空灰", "粉色", "紫色", "星光色"], 3999),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|存储:{storage}GB|电池:{battery}|系统:iPadOS",
        "detail_tpl": "Apple iPad {model} 配备 {cpu} 芯片，{screen} Liquid 视网膜显示屏，支持 Apple Pencil，超长续航。",
    },
    {
        "category": "平板",
        "brand": "华为",
        "title_tpl": "华为 {model} {storage}GB {color} 鸿蒙平板电脑",
        "models": [
            ("MatePad Pro 13.2", [256, 512], ["曜金黑", "晶钻白", "星河蓝"], 5199),
            ("MatePad Pro 11", [128, 256], ["曜金黑", "星河蓝", "晶钻白"], 3799),
            ("MatePad Air", [128, 256], ["曜金黑", "星河蓝", "羽砂紫"], 2699),
            ("MatePad 11", [128, 256], ["曜金黑", "海岛蓝", "冰霜银"], 1999),
            ("MatePad SE", [64, 128], ["曜金黑", "星际蓝"], 999),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|存储:{storage}GB|电池:{battery}|系统:鸿蒙OS",
        "detail_tpl": "华为 {model} 搭载 {cpu} 处理器，采用 {screen} 护眼全面屏，HarmonyOS 多屏协同，轻薄金属机身。",
    },
    {
        "category": "耳机",
        "brand": "Apple",
        "title_tpl": "Apple {model} {color} 无线耳机",
        "models": [
            ("AirPods Pro 2", ["白色"], 1899),
            ("AirPods 3", ["白色"], 1399),
            ("AirPods 2", ["白色"], 999),
        ],
        "params_tpl": "类型:{type}|芯片:{cpu}|续航:{battery}|防水:IPX4",
        "detail_tpl": "Apple {model} 搭载 {cpu} 芯片，自适应降噪，通透模式，空间音频，最长{battery}续航。",
    },
    {
        "category": "耳机",
        "brand": "华为",
        "title_tpl": "华为 {model} {color} 无线降噪耳机",
        "models": [
            ("FreeBuds Pro 3", ["陶瓷白", "星河蓝", "冰霜银"], 1499),
            ("FreeBuds 5i", ["陶瓷白", "星际黑", "海岛蓝"], 599),
            ("FreeBuds SE 2", ["陶瓷白", "星际黑"], 199),
        ],
        "params_tpl": "类型:{type}|芯片:{cpu}|续航:{battery}|防水:IPX4",
        "detail_tpl": "华为 {model} 支持主动降噪，{battery}超长续航，舒适佩戴体验。",
    },
    {
        "category": "笔记本电脑",
        "brand": "Apple",
        "title_tpl": "Apple MacBook {model} {color} {storage}GB {ram}GB 笔记本电脑",
        "models": [
            ("Pro 16 M3 Pro", [512, 1024], ["深空黑", "银色"], 19999, 18),
            ("Pro 14 M3 Pro", [512, 1024], ["深空黑", "银色"], 16999, 18),
            ("Air 15 M3", [256, 512], ["午夜色", "星光色", "深空灰", "银色"], 10499, 8),
            ("Air 13 M3", [256, 512], ["午夜色", "星光色", "深空灰", "银色"], 8999, 8),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|存储:{storage}GB|内存:{ram}GB|电池:{battery}|系统:macOS",
        "detail_tpl": "Apple MacBook {model} 搭载 {cpu} 芯片，{screen} Liquid 视网膜XDR显示屏，最长{battery}续航，轻薄铝合金机身。",
    },
    {
        "category": "笔记本电脑",
        "brand": "华为",
        "title_tpl": "华为 {model} {color} {storage}GB {ram}GB 轻薄本",
        "models": [
            ("MateBook X Pro 2024", [512, 1024], ["晴蓝", "砚黑", "皓月银"], 13999, 16),
            ("MateBook 14 2024", [512, 1024], ["皓月银", "深空灰", "原野绿"], 6099, 16),
            ("MateBook D 16", [512], ["皓月银", "深空灰"], 4699, 16),
        ],
        "params_tpl": "屏幕:{screen}|CPU:{cpu}|存储:{storage}GB|内存:{ram}GB|电池:{battery}|系统:Windows",
        "detail_tpl": "华为 {model} 搭载 {cpu} 处理器，{screen} 全面屏，超级终端多设备互联，超长续航。",
    },
]

SCREENS = {
    "手机": ["6.1英寸OLED", "6.36英寸OLED", "6.5英寸AMOLED", "6.7英寸AMOLED", "6.82英寸OLED"],
    "平板": ["10.9英寸LCD", "11英寸OLED", "12.9英寸miniLED", "13.2英寸OLED"],
    "笔记本电脑": ["13.3英寸Retina", "14.2英寸Liquid Retina XDR", "15.3英寸Liquid Retina", "16.2英寸Liquid Retina XDR"],
}
CPUS = {
    "Apple": ["A18 Pro", "A18", "A17 Pro", "A16", "A15"],
    "华为": ["麒麟9010", "麒麟9000S", "麒麟9000", "骁龙680"],
    "小米": ["骁龙8 Gen3", "骁龙8 Gen2", "天玑9300", "骁龙7+ Gen3"],
    "OPPO": ["天玑9300", "骁龙8 Gen3", "骁龙8+ Gen1", "天玑8200"],
    "vivo": ["天玑9300", "骁龙8 Gen3", "骁龙8 Gen2", "天玑9200+"],
}
CAMERAS = {
    "Apple": ["4800万主摄+1200万超广角", "4800万主摄+1200万超广角+1200万长焦"],
    "华为": ["5000万超感知+1300万超广角", "5000万主摄+2000万超广角+1200万长焦", "5000万主摄+4000万超广角+4800万微距"],
    "小米": ["5000万徕卡主摄+5000万超广角+5000万长焦", "5000万徕卡主摄+1300万超广角", "6400万主摄+800万超广角+200万微距"],
    "OPPO": ["5000万哈苏主摄+5000万超广角+6400万长焦", "5000万主摄+800万超广角+200万微距"],
    "vivo": ["5000万蔡司主摄+5000万超广角+6400万长焦", "5000万主摄+1300万超广角+200万虚化"],
}
BATTERIES = {
    "手机": ["3349mAh", "4000mAh", "4500mAh", "4700mAh", "5000mAh", "5160mAh", "5500mAh"],
    "平板": ["6000mAh", "7500mAh", "8300mAh", "10000mAh", "12000mAh"],
    "耳机": ["4小时", "6小时", "8小时", "30小时(含充电仓)"],
    "笔记本电脑": ["12小时", "15小时", "18小时", "20小时"],
}
AUDIO_CHIPS = {
    "Apple": ["H2芯片", "H1芯片"],
    "华为": ["麒麟A2", "麒麟A1"],
}
LAPTOP_CPUS = {
    "Apple": ["Apple M3 Max", "Apple M3 Pro", "Apple M3"],
    "华为": ["酷睿Ultra 9", "酷睿Ultra 7", "酷睿Ultra 5", "酷睿i7-1360P"],
}

COMMENT_POOLS = {
    "正面": [
        "续航很好，一天一充没问题", "拍照清晰，色彩还原真实",
        "系统流畅，不卡顿", "屏幕显示效果很好",
        "手感很好，大小适中", "充电速度很快，半小时充满",
        "外观漂亮，做工精致", "信号稳定，通话清晰",
        "运行速度快，玩游戏不卡", "性价比很高，值得购买",
    ],
    "负面": [
        "电池不耐用，需要一天两充", "拍照一般，夜景噪点多",
        "系统偶尔卡顿", "屏幕亮度不够，阳光下看不清",
        "价格偏高，性价比一般", "充电速度慢",
        "发热比较严重", "信号不稳定",
        "指纹识别不太灵敏", "边框容易沾指纹",
    ],
    "中性": [
        "整体还行，对得起这个价格", "用了两周，暂时没发现问题",
        "中规中矩，没有惊喜也没有失望", "作为日常使用够了",
        "第一次用这个品牌，体验还可以", "包装很精致，送人合适",
    ],
}

def gen_sku_id(brand: str, idx: int) -> str:
    raw = f"{brand}{idx}{random.randint(10000,99999)}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]

def gen_rating():
    return round(random.gauss(4.2, 0.5), 1)

def gen_comments():
    n = random.randint(3, 8)
    pool = COMMENT_POOLS["正面"] * 2 + COMMENT_POOLS["中性"] + COMMENT_POOLS["负面"]
    return "|".join(random.sample(pool, min(n, len(pool))))

def expand_models(brand_tpl: dict) -> list:
    expanded = []
    cat = brand_tpl["category"]
    for entry in brand_tpl["models"]:
        if cat == "耳机":
            model, colors, price = entry
            storages = [0]
            rams = [0]
        elif cat == "笔记本电脑":
            model, storages, colors, price, ram = entry
            rams = [ram]
        else:
            model, storages, colors, price = entry
            rams = [0]
        for storage in storages:
            for color in colors:
                expanded.append((model, storage, color, price, rams[0]))
    return expanded

def generate_synthetic_products(target_count: int = 300) -> list:
    products = []
    all_expanded = []
    for brand_tpl in PRODUCT_TEMPLATES:
        for entry in expand_models(brand_tpl):
            all_expanded.append((brand_tpl, entry))

    random.shuffle(all_expanded)
    idx = 0
    for brand_tpl, (model, storage, color, price, ram) in all_expanded:
        cat = brand_tpl["category"]
        storage_label = str(storage) if storage > 0 else ""
        ram_label = str(ram) if ram > 0 else ""

        title_kwargs = {"model": model, "color": color}
        if cat == "笔记本电脑":
            title_kwargs["storage"] = storage_label
            title_kwargs["ram"] = ram_label
        elif cat == "耳机":
            pass
        else:
            title_kwargs["storage"] = storage_label
        title = brand_tpl["title_tpl"].format(**title_kwargs)

        screen_list = SCREENS.get(cat, ["标准屏幕"])
        screen = random.choice(screen_list)

        if cat == "耳机":
            cpu = random.choice(AUDIO_CHIPS.get(brand_tpl["brand"], ["H1芯片"]))
            audio_type = "主动降噪" if "Pro" in model else "半入耳式"
            battery = random.choice(BATTERIES.get(cat, ["6小时"]))
            params = brand_tpl["params_tpl"].format(type=audio_type, cpu=cpu, battery=battery)
            detail = brand_tpl["detail_tpl"].format(model=model, cpu=cpu, battery=battery)
        elif cat == "笔记本电脑":
            cpu = random.choice(LAPTOP_CPUS.get(brand_tpl["brand"], ["M3"]))
            battery = random.choice(BATTERIES.get(cat, ["15小时"]))
            params = brand_tpl["params_tpl"].format(screen=screen, cpu=cpu, storage=storage_label, ram=ram_label, battery=battery)
            detail = brand_tpl["detail_tpl"].format(model=model, screen=screen, cpu=cpu, storage=storage_label, ram=ram_label, battery=battery)
        else:
            cpu = random.choice(CPUS.get(brand_tpl["brand"], ["骁龙8"]))
            camera = random.choice(CAMERAS.get(brand_tpl["brand"], ["5000万主摄"]))
            battery = random.choice(BATTERIES.get(cat, ["4500mAh"]))
            params = brand_tpl["params_tpl"].format(screen=screen, cpu=cpu, camera=camera, storage=storage_label, battery=battery)
            detail = brand_tpl["detail_tpl"].format(model=model, screen=screen, cpu=cpu, camera=camera, storage=storage_label, battery=battery)

        products.append({
            "sku_id": gen_sku_id(brand_tpl["brand"], idx),
            "title": title,
            "category": cat,
            "brand": brand_tpl["brand"],
            "price": float(price),
            "params": params,
            "detail": detail,
            "comments": gen_comments(),
            "rating": gen_rating(),
            "source": "synthetic",
        })
        idx += 1
        if idx >= target_count:
            break
    return products

def save_products(products: list, path: str = "data_pipeline/raw_products.json"):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)
    print(f"[OK] 共生成 {len(products)} 条商品数据，已保存到 {path}")

if __name__ == "__main__":
    products = generate_synthetic_products(300)
    save_products(products)
