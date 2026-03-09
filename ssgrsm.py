# 파일명: SSGprov8.py
import streamlit as st
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

# --- 웹페이지 기본 설정 ---
st.set_page_config(page_title="클라우드 SSG 소싱", page_icon="☁️", layout="centered")

st.title("☁️ SSG 모바일 클라우드 크롤러 (JS엔진 탑재)")
st.write("화면 구조와 상관없이 서버 내부의 원본 데이터(가격, 재고, 옵션)를 정확히 추출합니다.")

# --- 입력 칸 ---
url = st.text_input("🔗 SSG 상품 URL 입력:")

# --- 크롤링 실행 ---
if st.button("🚀 크롤링 시작", type="primary", use_container_width=True):
    if not url:
        st.warning("URL을 입력해주세요.")
    else:
        status_text = st.empty()
        
        # 클라우드/모바일 환경에 맞춘 크롬 드라이버 설정
        chrome_options = Options()
        chrome_options.add_argument("--headless") 
        chrome_options.add_argument("--no-sandbox") 
        chrome_options.add_argument("--disable-dev-shm-usage") 
        chrome_options.add_argument("--disable-gpu") 
        chrome_options.add_argument("--window-size=1920,1080") 
        
        try:
            driver = webdriver.Chrome(options=chrome_options)
            
            # 1. 웹페이지 접속
            status_text.info("1/3: 웹페이지 접속 중... (5초 대기)")
            driver.get(url)
            time.sleep(5)
            
            # 2. 상품명 추출
            status_text.info("2/3: 상품명 확인 중... (5초 대기)")
            title = "상품명 확인불가"
            try:
                # 대표님이 주신 코드에 있던 확실한 클래스명 우선 적용
                title = driver.find_element(By.CSS_SELECTOR, "h2.cdtl_info_tit").text.strip()
            except:
                try:
                    title = driver.find_element(By.CLASS_NAME, 'cdtl_info_tit_txt').text.strip()
                except:
                    pass
            time.sleep(5)
            
            # 3. 내부 데이터(JavaScript Object) 통째로 추출
            status_text.info("3/3: 서버 원본 데이터(옵션/가격/재고) 추출 중... (5초 대기)")
            
            # 대표님의 코드에서 발췌한 강력한 자바스크립트 추출 엔진
            script = """
            var out = [];
            function add(l) { 
                if(l && Array.isArray(l)) { 
                    l.forEach(i => {
                        out.push({
                            's': i.salestrNm || '대표점포',
                            'o1': i.uitemOptnNm1 || '-',
                            'o2': i.uitemOptnNm2 || '-',
                            'p': i.bestAmt || i.sellprc || 0,
                            'q': i.usablInvQty || 0
                        });
                    }); 
                } 
            }
            if(window.resultItemObj) { 
                add(resultItemObj.salestrUitemList); 
                add(resultItemObj.uitemObjList); 
            }
            if(window.window.uitemObjArr) { add(uitemObjArr); }
            return out;
            """
            
            # 자바스크립트 실행 및 결과 받아오기
            inventory = driver.execute_script(script)
            time.sleep(5)
            
            status_text.success("✅ 크롤링 완벽 성공!")
            
            # --- 데이터 가공 (중복 제거 및 표 만들기) ---
            parsed_data = []
            seen_options = set()
            
            if inventory:
                for r in inventory:
                    # 중복 방지를 위한 고유키 생성 (대표님 코드 로직 적용)
                    unique_key = f"{r['s']}_{r['o1']}_{r['o2']}_{r['p']}"
                    
                    if unique_key not in seen_options:
                        parsed_data.append({
                            "점포명": r['s'],
                            "옵션1": r['o1'],
                            "옵션2": r['o2'],
                            "가격(원)": format(int(r['p']), ','), # 보기 좋게 콤마 추가
                            "재고수량": r['q']
                        })
                        seen_options.add(unique_key)
            else:
                st.error("⚠️ 내부 데이터를 찾을 수 없는 상품입니다.")
                
            # --- 결과 표시 ---
            st.markdown("---")
            st.write(f"**■ 상품명:** {title}")
            
            if parsed_data:
                df = pd.DataFrame(parsed_data)
                
                # 웹페이지 화면에 예쁜 표 형태로 데이터 출력
                st.write("**■ 옵션 및 재고 현황:**")
                st.dataframe(df, use_container_width=True)
                
                # --- 엑셀(CSV) 다운로드용 데이터 재가공 ---
                download_df = pd.DataFrame({
                    "상품명": [title] * len(parsed_data),
                    "점포명": df["점포명"],
                    "옵션1": df["옵션1"],
                    "옵션2": df["옵션2"],
                    "가격(원)": df["가격(원)"],
                    "재고수량": df["재고수량"],
                    "URL": [url] * len(parsed_data)
                })
                
                csv_data = download_df.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label="📥 엑셀(CSV) 다운로드",
                    data=csv_data,
                    file_name="SSG_원천데이터_결과.csv",
                    mime="text/csv",
                    use_container_width=True
                )

        except Exception as e:
            status_text.error(f"❌ 크롤링 중 오류 발생: {e}")
            
        finally:
            if 'driver' in locals():
                driver.quit()