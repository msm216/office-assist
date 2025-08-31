import os
import shutil
import pandas as pd
import json

def create_folder(path, indent_level=0):
    if not os.path.exists(path):
        os.makedirs(path)
        print(f"{'-' * indent_level} Created folder: {path}")
    else:
        print(f"{'-' * indent_level} Folder already exists, skipping: {path}")
    return path

def save_json(data, file_path):
    with open(file_path, "w") as f:
        json.dump(data, f, indent=4)
    print(f"Updated JSON file: {file_path}")

def prepare_charger_config(charger_row):
    return {
        "SN": str(charger_row["SN"]).strip(),
        "Version": str(charger_row["Version"]).strip(),
        "Charger ID": str(int(float(charger_row["Charger ID"]))) if charger_row["Charger ID"] else "",
        "Limit [kW]": str(charger_row["Limit [kW]"]).strip(),
        "Firmware": str(charger_row["Firmware"]).strip(),
        "Update": str(charger_row["Update"]).strip(),
        "SIM No.": str(charger_row["SIM No."]).strip(),
        "PUK": str(int(float(charger_row["PUK"]))) if charger_row["PUK"] else ""
    }

def prepare_owner_config(owner_row):
    return {
        "Full Name": owner_row["Full Name"],
        "OCPP URL": owner_row["OCPP URL"],
        "APN": owner_row["APN"],
        "APN User": owner_row["APN User"],
        "APN PW": owner_row["APN PW"],
        "Contact Person": owner_row["Contact Person"],
        "Email": owner_row["Email"],
        "Phone": owner_row["Phone"]
    }

def create_charging_structure(root_path, excel_file_path):
    '''
    # 清空目标目录
    if os.path.exists(root_path):
        shutil.rmtree(root_path)
    os.makedirs(root_path, exist_ok=True)
    print(f"Target repository {root_path} cleaned.")
    '''
    # 读取 Excel 文件
    data = pd.ExcelFile(excel_file_path)

    # 读取 Chargers, Sites 和 Clients 表
    chargers_df = data.parse("Chargers").fillna("").applymap(lambda x: x.strip() if isinstance(x, str) else x)
    sites_df = data.parse("Sites").fillna("").applymap(lambda x: x.strip() if isinstance(x, str) else x)
    clients_df = data.parse("Clients").fillna("").applymap(lambda x: x.strip() if isinstance(x, str) else x)

    # 找出 Chargers 表中引用的唯一 Owners
    referenced_owners = chargers_df["Owner"].unique()

    # 为每个在 Chargers 中引用到的 Owner 创建文件夹结构
    for owner_name in referenced_owners:
        if not owner_name:
            continue

        # 在 Clients 表中查找匹配的 Owner 行
        matching_clients = clients_df[clients_df["Title"] == owner_name]
        
        # 如果未找到对应的 Owner，跳过该项并打印警告信息
        if matching_clients.empty:
            print(f"Warning: Owner '{owner_name}' in Chargers table does not exist in Clients table.")
            continue

        # 获取匹配的 Owner 行
        owner_row = matching_clients.iloc[0]
        owner_title = owner_row["Title"]
        owner_folder = create_folder(os.path.join(root_path, owner_title.strip()))

        # 创建 Owner 文件夹的 prop.json
        owner_config = prepare_owner_config(owner_row)
        save_json(owner_config, os.path.join(owner_folder, "prop.json"))

        # 创建 stock 文件夹，用于存放没有 Site Installed 信息的 Chargers
        stock_folder = create_folder(os.path.join(owner_folder, "stock"), 1)

        # 找出此 Owner 名下所有的 Sites
        owner_sites = sites_df[sites_df["Owner"] == owner_name]
        for _, site_row in owner_sites.iterrows():
            zip_code = site_row["Zip"]
            city = site_row["City"]
            address = site_row["Address"]
            site_title = site_row["Title"]

            # 处理缺少 City 或 Zip 或 Address 的情况
            if zip_code == "" or city == "" or address == "":
                chargers_at_site = chargers_df[chargers_df["Site Installed"] == site_title]
                for _, charger_row in chargers_at_site.iterrows():
                    charger_id_str = str(int(float(charger_row["Charger ID"]))) if charger_row["Charger ID"] else ""
                    charger_folder = create_folder(os.path.join(owner_folder, f"{charger_row['SN']} ({charger_id_str})".strip()), 2)

                    # 创建 Charger 文件夹的 config.json
                    charger_config = prepare_charger_config(charger_row)
                    save_json(charger_config, os.path.join(charger_folder, "config.json"))
                continue

            # 创建 Zip-City 文件夹
            zip_city_folder = create_folder(os.path.join(owner_folder, f"{zip_code} {city}".strip()), 2)

            # 创建 Address 文件夹
            address_folder = create_folder(os.path.join(zip_city_folder, address.strip()), 3)

            # 为 Address 文件夹创建相关 Charger 文件夹
            chargers_at_site = chargers_df[chargers_df["Site Installed"] == site_title]
            for _, charger_row in chargers_at_site.iterrows():
                charger_id_str = str(int(float(charger_row["Charger ID"]))) if charger_row["Charger ID"] else ""
                charger_folder = create_folder(os.path.join(address_folder, f"{charger_row['SN']} ({charger_id_str})".strip()), 4)

                # 创建 Charger 文件夹的 config.json
                charger_config = prepare_charger_config(charger_row)
                save_json(charger_config, os.path.join(charger_folder, "config.json"))

        # 将没有 Site Installed 信息的 Chargers 放入 stock 文件夹
        chargers_without_site = chargers_df[(chargers_df["Site Installed"] == "") & (chargers_df["Owner"] == owner_name)]
        for _, charger_row in chargers_without_site.iterrows():
            charger_id_str = str(int(float(charger_row["Charger ID"]))) if charger_row["Charger ID"] else ""
            charger_folder = create_folder(os.path.join(stock_folder, f"{charger_row['SN']} ({charger_id_str})".strip()), 2)

            # 创建 Charger 文件夹的 config.json
            charger_config = prepare_charger_config(charger_row)
            save_json(charger_config, os.path.join(charger_folder, "config.json"))

    print("Folders updated.")



if __name__ == "__main__":

    source_directory = r'C:\\Users\\ShaomengMao\\Pictures\\Sites\\DACH_Commissionings.xlsx'
    target_directory = r'C:\\Users\\ShaomengMao\\Pictures\\Sites\\root'

    create_charging_structure(target_directory, source_directory)