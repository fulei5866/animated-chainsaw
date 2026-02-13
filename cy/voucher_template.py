import pandas as pd
from config import TEMPLATE_SAVE_PATH, TEMPLATE_COLUMNS

def generate_voucher_template():
    """
    生成凭证Excel导入空白模板
    运行后在当前目录生成「凭证导入模板.xlsx」，直接打开填写即可
    """
    try:
        # 创建空的DataFrame，列名严格对应模板规范
        df_template = pd.DataFrame(columns=TEMPLATE_COLUMNS)
        # 写入Excel，不保留索引（避免导入时多出Unnamed列）
        df_template.to_excel(
            TEMPLATE_SAVE_PATH,
            sheet_name="凭证导入表",
            index=False,
            engine="openpyxl"
        )
        print(f"✅ 空白凭证模板生成成功！保存路径：{TEMPLATE_SAVE_PATH}")
        print("💡 提示：直接打开Excel，在「凭证导入表」工作表中填写数据即可")
        return True
    except Exception as e:
        print(f"❌ 模板生成失败：{str(e)}")
        return False

# 运行即生成模板
if __name__ == "__main__":
    generate_voucher_template()