#!/usr/bin/env python3
"""
DB 스키마 마이그레이션 스크립트
- llm_api_calls 테이블에 누락된 컬럼 추가
- conversations 테이블에 이미지 관련 컬럼 추가
"""

import asyncio
import os
import sys
from dotenv import load_dotenv
from sqlalchemy import text

# 프로젝트 루트 경로를 sys.path에 추가
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database.models import PostgreSQLDatabaseManager

# .env 파일 로드
load_dotenv()

async def check_and_add_columns():
    """누락된 컬럼을 확인하고 추가"""
    
    # PostgreSQLDatabaseManager 사용
    db_manager = PostgreSQLDatabaseManager()
    await db_manager.initialize()
    
    session = await db_manager.get_session()
    
    try:
        print("🔍 DB 스키마 체크 시작...")
        
        # 1. llm_api_calls 테이블의 컬럼 확인
        print("\n📊 llm_api_calls 테이블 체크...")
        llm_columns_result = await session.execute(text("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'llm_api_calls'
        """))
        llm_columns = llm_columns_result.fetchall()
        
        existing_llm_columns = {col.column_name for col in llm_columns}
        print(f"✅ 현재 llm_api_calls 컬럼: {existing_llm_columns}")
        
        # call_type 컬럼 추가 (없는 경우)
        if 'call_type' not in existing_llm_columns:
            print("🔧 call_type 컬럼 추가 중...")
            await session.execute(text("""
                ALTER TABLE llm_api_calls 
                ADD COLUMN IF NOT EXISTS call_type VARCHAR(20) DEFAULT 'llm'
            """))
            await session.commit()
            print("✅ call_type 컬럼 추가 완료")
        
        # total_cost를 total_cost_usd로 이름 변경 (있는 경우)
        if 'total_cost' in existing_llm_columns and 'total_cost_usd' not in existing_llm_columns:
            print("🔧 total_cost 컬럼을 total_cost_usd로 이름 변경 중...")
            await session.execute(text("""
                ALTER TABLE llm_api_calls 
                RENAME COLUMN total_cost TO total_cost_usd
            """))
            await session.commit()
            print("✅ total_cost → total_cost_usd 이름 변경 완료")
        
        # 이미지 관련 컬럼들 추가
        image_related_columns = [
            ('image_prompt', 'TEXT'),
            ('image_size', 'VARCHAR(20)'),
            ('image_quality', 'VARCHAR(20)'),
            ('image_aspect_ratio', 'VARCHAR(10)'),
            ('image_file_path', 'TEXT'),
            ('image_file_name', 'VARCHAR(255)')
        ]
        
        for col_name, col_type in image_related_columns:
            if col_name not in existing_llm_columns:
                print(f"🔧 {col_name} 컬럼 추가 중...")
                await session.execute(text(f"""
                    ALTER TABLE llm_api_calls 
                    ADD COLUMN IF NOT EXISTS {col_name} {col_type}
                """))
                await session.commit()
                print(f"✅ {col_name} 컬럼 추가 완료")
        
        # 2. conversations 테이블의 컬럼 확인
        print("\n📊 conversations 테이블 체크...")
        conv_columns_result = await session.execute(text("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'conversations'
        """))
        conv_columns = conv_columns_result.fetchall()
        
        existing_conv_columns = {col.column_name for col in conv_columns}
        print(f"✅ 현재 conversations 컬럼: {existing_conv_columns}")
        
        # 이미지 관련 컬럼들 추가
        image_columns = [
            ('image_generation_enabled', 'BOOLEAN DEFAULT FALSE'),
            ('image_file_path', 'TEXT'),
            ('image_file_name', 'VARCHAR(255)'),
            ('image_url', 'TEXT'),
            ('image_provider', 'VARCHAR(50)'),
            ('image_model', 'VARCHAR(100)'),
            ('image_generation_cost', 'DECIMAL(8,6) DEFAULT 0')
        ]
        
        for col_name, col_type in image_columns:
            if col_name not in existing_conv_columns:
                print(f"🔧 {col_name} 컬럼 추가 중...")
                await session.execute(text(f"""
                    ALTER TABLE conversations 
                    ADD COLUMN IF NOT EXISTS {col_name} {col_type}
                """))
                await session.commit()
                print(f"✅ {col_name} 컬럼 추가 완료")
        
        # 3. 인덱스 추가 (선택사항)
        print("\n📊 인덱스 추가...")
        
        # call_type 인덱스
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_llm_calls_type_date 
            ON llm_api_calls(call_type, call_date)
        """))
        await session.commit()
        print("✅ idx_llm_calls_type_date 인덱스 추가 완료")
        
        # image_generation_enabled 인덱스
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_conversations_image_enabled 
            ON conversations(image_generation_enabled, created_at)
        """))
        await session.commit()
        print("✅ idx_conversations_image_enabled 인덱스 추가 완료")
        
        print("\n🎉 DB 스키마 마이그레이션 완료!")
        
        # 4. 최종 스키마 확인
        print("\n📋 최종 스키마 확인:")
        
        # llm_api_calls 최종 컬럼
        final_llm_result = await session.execute(text("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'llm_api_calls'
            ORDER BY ordinal_position
        """))
        final_llm_columns = final_llm_result.fetchall()
        print("\n✅ llm_api_calls 테이블 컬럼:")
        for col in final_llm_columns:
            print(f"  - {col.column_name}: {col.data_type}")
        
        # conversations 최종 컬럼
        final_conv_result = await session.execute(text("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'conversations'
            AND column_name LIKE 'image%'
            ORDER BY ordinal_position
        """))
        final_conv_columns = final_conv_result.fetchall()
        print("\n✅ conversations 테이블 이미지 관련 컬럼:")
        for col in final_conv_columns:
            print(f"  - {col.column_name}: {col.data_type}")
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        await session.rollback()
    finally:
        await session.close()
        await db_manager.close()
        print("\n✅ DB 연결 종료")

async def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("🚀 PersonaChat DB 스키마 마이그레이션")
    print("=" * 60)
    
    await check_and_add_columns()
    
    print("\n" + "=" * 60)
    print("✅ 마이그레이션 완료!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())