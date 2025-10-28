import re
import pandas as pd

def process_data(raw_data):
    """
    Tách dữ liệu thô thành các cột: Tên, SĐT, Địa chỉ, Tiền COD, Số lượng cây.
    """
    results = []
    lines = [line.strip() for line in raw_data.split('\n') if line.strip()]

    # Danh sách các từ khóa thường xuất hiện trong địa chỉ (giúp phân biệt Tên và Địa chỉ)
    ADDRESS_KEYWORDS = ['thôn', 'xã', 'phường', 'tỉnh', 'huyện', 'quận', 'tp', 'đường', 'hẻm', 'số', 'ấp', 'khu', 'đc']

    for line in lines:
        data = {
            'Tên': '',
            'Số điện thoại': '',
            'Địa chỉ': '',
            'Tiền COD (VNĐ)': 0,
            'Số lượng cây': 1
        }
        
        remaining_text = line
        
        # --- 1. Tách Tiền COD và Số lượng cây ---
        
        # Mẫu: thu 400k, thu 700k(2 cây), thu 0đ
        cod_match = re.search(r'(_thu\s?|\s?thu\s?)(\d+[kđ])(\(.*\))?$', remaining_text, re.IGNORECASE)
        
        if cod_match:
            full_cod_str = cod_match.group(0).strip()
            remaining_text = remaining_text.replace(full_cod_str, '').strip().rstrip('_')

            # Trích xuất Tiền COD (400k -> 400000)
            cod_str = cod_match.group(2).lower().replace('thu', '').strip()
            if 'k' in cod_str:
                data['Tiền COD (VNĐ)'] = int(cod_str.replace('k', '')) * 1000
            elif 'đ' in cod_str:
                data['Tiền COD (VNĐ)'] = int(cod_str.replace('đ', ''))
            
            # Trích xuất Số lượng cây
            if cod_match.group(3):
                # Tìm số trong ngoặc đơn (2 cây)
                qty_match = re.search(r'\d+', cod_match.group(3))
                if qty_match:
                    data['Số lượng cây'] = int(qty_match.group(0))

        # --- 2. Tách Số điện thoại ---
        
        # Mẫu: 09... , 08... , 03... (10 hoặc 11 số)
        # Tìm tất cả các số điện thoại có thể
        phone_matches = re.findall(r'(0\d{9,10})|(\d{1,3}\s?\d{3,4}\s?\d{3,4})', remaining_text)
        
        if phone_matches:
            # Chọn SĐT đầu tiên tìm thấy
            # Xử lý kết quả từ re.findall vì nó trả về tuple lồng nhau
            for match in phone_matches:
                phone_num = (match[0] or match[1]).replace(' ', '')
                if len(phone_num) >= 9:
                    data['Số điện thoại'] = phone_num
                    # Loại bỏ SĐT khỏi chuỗi để dễ dàng tách Tên và Địa chỉ
                    remaining_text = remaining_text.replace(phone_num, '').strip('_')
                    break # Chỉ lấy số điện thoại đầu tiên
        
        # --- 3. Tách Tên và Địa chỉ ---
        
        parts = [p.strip() for p in re.split(r'[_,]', remaining_text) if p.strip()]
        
        # Heuristic: Tìm điểm phân tách hợp lý nhất giữa Tên và Địa chỉ
        best_split_index = -1
        
        # Duyệt qua các phần được tách, tìm phần bắt đầu bằng từ khóa Địa chỉ
        for i, part in enumerate(parts):
            first_word = part.lower().split()[0].rstrip('.,')
            if first_word in ADDRESS_KEYWORDS:
                best_split_index = i
                break
        
        # Nếu tìm thấy điểm phân tách
        if best_split_index > 0:
            name_parts = parts[:best_split_index]
            address_parts = parts[best_split_index:]
            
            data['Tên'] = ' '.join(name_parts).replace('_', ' ').strip()
            data['Địa chỉ'] = ', '.join(address_parts).replace('_', ' ').strip()
        else:
            # Trường hợp không có từ khóa rõ ràng, lấy phần đầu làm Tên, phần còn lại làm Địa chỉ
            # Hoặc nếu chỉ có 2 phần, phần đầu là tên
            if len(parts) > 1 and not any(parts[0].lower().startswith(kw) for kw in ADDRESS_KEYWORDS):
                 # Giả định phần đầu tiên (từ dấu phẩy/gạch dưới đầu tiên) là Tên
                data['Tên'] = parts[0].replace('_', ' ').strip()
                data['Địa chỉ'] = ', '.join(parts[1:]).replace('_', ' ').strip()
            else:
                # Nếu không thể tách, gán toàn bộ phần còn lại vào Địa chỉ và cố gắng tìm Tên (Phần đầu)
                data['Địa chỉ'] = line
                # Cố gắng lấy Tên (Lấy cụm từ đầu tiên trước dấu _ hoặc ,)
                name_guess = re.split(r'[_,\s]', line.strip())[0]
                if len(name_guess) > 1 and not re.match(r'\d+', name_guess): # Tên không phải là số
                    data['Tên'] = name_guess
                    data['Địa chỉ'] = line.replace(name_guess, '').strip('_, ')


        # Chuẩn hóa cuối cùng
        if data['Tên'] == '':
            # Nếu tên vẫn trống, cố gắng lấy phần đầu chuỗi
            data['Tên'] = remaining_text.split('_')[0].split(',')[0].strip()
            
        # Loại bỏ các ký tự thừa trong Tên
        data['Tên'] = data['Tên'].replace('_', ' ').strip()
        
        results.append(data)

    return results

# --- Dữ liệu Đầu vào ---
raw_data = """
Cường nguyễn_0886478678_261 thôn hòa đông xã eana tỉnh daklak_thu 400k
Huỳnh quang thái_0932046238 Thái barbershop  ấp Chiến Thắng, xã Tân Hộ Cơ, Đồng Tháp_thu 400k
0904448396  
Nguyễn Chí Bình
Hẻm 01, đường Trần Nam Trung, thôn Phước Tân, xã Phước Đồng, TP. Nha Trang, Khánh Hoà_thu 400k
Trần tuấn vũ
0393939549  
Ấp bà phái long nguyên bàu bàng bịn duong_thu 700k(2 cây)
Hạnh phúc muộn màng_0862562752_xã sơn tịnh đội 6 thôn đông quảng ngãi_thu 400k
Tú oanh_0349685528_Đường nh14 thới hoà bến cát bình dương_thu 400k
Nguyễn thành trí_0589222252_Thôn 1 thị trấn phú hoà huyện chư păh gia lai_thu 700k(2 cây)
Quang thanh_091 8686536_105/13, nguyễn an ninh, p. Vĩnh lạc,  tp rạch giá, kiên giang. ( củ)_thu 400k
Nắng_0922999902_Thôn dầu sơn.xã cam lâm.tỉnh khánh hoà_thu 700k(2 cây)
Bảo kaka_0977456368_Ấp Phước Long 1 xa duong minh châu Tây ninh_thu 300k
Phong vũ_0383178484_Phú quốc ,gần cầu suối cao 2 ,xã cửa dương_thu 400k
Chí cường_0929123439_Số 4 khu 3 đường số 5 khu dân cư chánh nghĩa, phường thủ dầu một, tphcm_thu 400k
Quốc Cường_Quốc cường, Thôn Mỹ Thạnh Bắc, xã Nghĩa Giang, tỉnh Quảng Ngãi. Sdt 0967300117_thu 0đ
Nhật trần quang_Số 8 Nguyễn chí thanh phường hiệp an thủ dầu một bình dương  
0911579775_thu 400k
Văn sơn_0975507787
59 Nguyễn Văn Cừ , Eakar , Eakar, Đak Lak_thu 400k
Ntrinh_SĐT: 0335151539  /  0366201612
ĐC: số nhà 50 đường 16A thôn 3 phường TÂN AN tỉnh ĐAKLAK_thu 400k
Lnt loan_18/9 Nguyễn Nhữ lãm phú Thọ Hòa Tân Phú TP HCM Loan Lê..0935742637_thu 200k
Ngode_0946565484_104/7 đường cầu kinh, p Tân Tạo a,Q Bình Tân TP HCM_thu 400k
Phu_0966 264 949_Thi tráng trần dề quyên tràn dề tình sóc trăng_thu 400k
Tài_0377191999_Đặng Văn Tài, ấp chợ xã Lưu Nghiệp Anh, tỉnh Vĩnh Long_thu 400k
Đông_0983543188 Nguyen van Đong thon phú thuong tứ yên song lô vĩnh phuc_thu 400k
Nguyễn đông quân_Đc: 181 Thôn 1, Hoà Ninh, Di Linh, Lâm Đồng
Sđt: 0962122764 (Quân)_thu 400k
Kiều lê_Xã Đức Hòa thượng.đức hòa long an.0938715380_thu 400k
Hai_Đường H Lô khóm 1. Tp Bạc Liêu 09078022121. Anh Mẫn_thu 400k
Phạm văn tấn_0913450646_Ấp Vĩnh Lộc 1 xã Tân Thuận huyện Vĩnh Thuận tỉnh Kiên Giang_thu 400k
Thương_20/38 đường số 10,khu dân cư Vĩnh Phú 1,giai đoạn 2 phường Vĩnh Phú,tp Thuận An,Bình dương..0944072292_thu 400k
Minh trần_0933592675_Đg số 11, tân hưng, bà rịa_thu 400k
Quốc Đông_0933207788_Giao địa chỉ này nha shop: Tổ 1 khu phố hoá nhựt phường tân vĩnh hiệp, thành phố tân uyên, tỉnh bình dương_thu 400k
Lê phương_0906224700 , địa chỉ,867/3b tổ 55 khu phố 28 phường An Phú Đông quận 12 hcm_thu 400k
Thanh quý_0344000029_Phước hào xã Phú Tân cu Nai là  xã Phước thuận ( áp Phước hòa ) châu thành sóc trăng_thu 400k
Hiếu hồng_0931443272_28/27/11B Phan Tây Hồ,p7, phú nhuận,tphcm_thu 700k(2 cây)
Chị 9
Số 135 khu 2 ấp Long bình xã Long hiệp bến lức Long an  
0388169269 thu 800k(2cay)
Tấn sơn_0378374309_Địa chị.đền thờ Đức mẹ hien linh.xa hưng nhượng huyện giom trom bên tre_thu 400k
"""

# Chạy hàm xử lý dữ liệu
processed_data = process_data(raw_data)

# --- Hiển thị kết quả bằng Pandas DataFrame (Tùy chọn) ---
# Dùng Pandas để hiển thị dưới dạng bảng rõ ràng (cần cài đặt: pip install pandas)
df = pd.DataFrame(processed_data)

# Định dạng cột Tiền COD
df['Tiền COD (VNĐ)'] = df['Tiền COD (VNĐ)'].apply(lambda x: f'{x:,}')

# Sắp xếp lại cột cho dễ nhìn
df = df[['Tên', 'Số điện thoại', 'Địa chỉ', 'Tiền COD (VNĐ)', 'Số lượng cây']]

print("--- Kết quả Tách Dữ liệu ---")
print(df.to_string())

# --- Tổng kết ---
total_trees = df['Số lượng cây'].sum()
print(f"\n✅ Tổng số cây: {total_trees}")
