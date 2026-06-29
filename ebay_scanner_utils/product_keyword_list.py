# ==============================================================================
# SCANNER TARGET CATALOG CONFIGURATION
# ==============================================================================
#
# This dictionary serves as the master taxonomy of predefined target products
# explicitly tracked by the ebay_scanner system.
#
# Structure & Scalability:
# - Products are categorized into semantic market segments (keys) containing
#   exact string identifier tokens (values) used for cross-marketplace matching.
# - The loop flattens this dictionary into 'super_product_list' for high-speed,
#   sequential batch lookups.
#
# NOTE: This list is dynamic and can be arbitrarily extended, modified, or
# scaled with additional categories and product keywords to meet your custom
# target niche requirements.
#
# ==============================================================================

all_products = {
    "smartphones_tablets": [
        "iphone 12 64gb",
        "iphone 12 128gb",
    ],

    "gaming_products": [
        "playstation 4 slim",
        "playstation 4 pro",
    ],

    "laptop_products": [
        "macbook air 2017",
        "macbook air 2018",
    ],

    "audio_products": [
        "sony wh-1000xm3",
        "sony wh-1000xm4",
    ],

    "smart_devices": [
        "gopro hero 8",
        "gopro hero 9",
    ],

    "hardware_products": [
        "ssd 1tb samsung",
        "ssd 500gb samsung",
    ],

    "lego_products": [
    "lego city police station",
    "lego city fire station",
    ],

    "smart_home_products":  [
    "philips hue starter kit",
    "philips hue bridge",
],
    "home_appliance_products": [
        "dyson v8",
        "dyson v10",
    ],

    "camera_products": [
        "canon eos m50",
        "canon eos 250d",
    ],

    "fitness_products": [
        "fitbit charge 5",
        "fitbit versa 4",
    ],

    "tools_diy_products": [
    "bosch cordless drill 18v",
    "makita drill set 18v",
    ],

    "office_products": [
        "hp officejet pro printer",
        "brother laser printer hl l2350dw",
    ],

    "travel_products": [
    "samsonite carry on suitcase",
    "american tourister luggage set",
    ],

    "music_instruments": [
        "yamaha keyboard psr e373",
        "casio keyboard ct x700",
    ],

    "security_products": [
        "arlo security camera",
        "eufy security camera",
    ],

    "pc_peripherals": [
        "logitech g502 mouse",
        "logitech g pro wireless",
    ],

    "network_products": [
        "tp link wifi 6 router",
        "mesh wifi system deco",
    ],

    "kitchen_appliances": [
        "nutribullet blender",
        "nutri ninja blender",
    ]

}

super_product_list = []
for product_group, products in all_products.items():
    super_product_list.extend(products)

