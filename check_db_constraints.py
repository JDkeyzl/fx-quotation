#!/usr/bin/env python3
"""
检查数据库约束状态
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils.db_manager import get_db_manager
from sqlalchemy import text

def check_constraints():
    """检查数据库约束"""
    db_manager = get_db_manager()
    
    # 初始化数据库连接（使用项目内的配置文件）
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config', 'settings.json')
    db_manager.initialize(config_path)
    
    try:
        with db_manager.get_session_context() as session:
            # 检查唯一约束
            result = session.execute(text("""
                SELECT 
                    conname as constraint_name,
                    contype as constraint_type,
                    pg_get_constraintdef(oid) as constraint_definition
                FROM pg_constraint
                WHERE conrelid = 'parts'::regclass
                AND contype = 'u'
                ORDER BY conname;
            """))
            
            print("=" * 60)
            print("当前 parts 表的唯一约束：")
            print("=" * 60)
            constraints = list(result)
            if not constraints:
                print("❌ 没有找到唯一约束！")
            else:
                for row in constraints:
                    print(f"约束名: {row[0]}")
                    print(f"类型: {row[1]}")
                    print(f"定义: {row[2]}")
                    print("-" * 60)
            
            # 检查索引
            result = session.execute(text("""
                SELECT 
                    indexname,
                    indexdef
                FROM pg_indexes
                WHERE tablename = 'parts'
                AND indexname LIKE '%part_number%'
                ORDER BY indexname;
            """))
            
            print("\n" + "=" * 60)
            print("当前 parts 表的 part_number 相关索引：")
            print("=" * 60)
            indexes = list(result)
            if not indexes:
                print("❌ 没有找到相关索引！")
            else:
                for row in indexes:
                    print(f"索引名: {row[0]}")
                    print(f"定义: {row[1]}")
                    print("-" * 60)
            
            # 检查数据冲突
            result = session.execute(text("""
                SELECT 
                    part_number, 
                    unit, 
                    COUNT(*) as count,
                    STRING_AGG(id::text, ', ') as ids
                FROM parts 
                GROUP BY part_number, unit 
                HAVING COUNT(*) > 1;
            """))
            
            print("\n" + "=" * 60)
            print("检查 (part_number, unit) 组合重复：")
            print("=" * 60)
            conflicts = list(result)
            if not conflicts:
                print("✓ 没有发现重复的 (part_number, unit) 组合")
            else:
                print(f"⚠️ 发现 {len(conflicts)} 个重复组合：")
                for row in conflicts:
                    print(f"  part_number: {row[0]}, unit: {row[1]}, 数量: {row[2]}, IDs: {row[3]}")
            
            # 检查同一 part_number 不同 unit 的情况
            result = session.execute(text("""
                SELECT 
                    part_number,
                    COUNT(DISTINCT unit) as unit_count,
                    STRING_AGG(DISTINCT unit, ', ') as units
                FROM parts 
                GROUP BY part_number 
                HAVING COUNT(DISTINCT unit) > 1;
            """))
            
            print("\n" + "=" * 60)
            print("检查同一 part_number 不同 unit 的情况：")
            print("=" * 60)
            multi_units = list(result)
            if not multi_units:
                print("✓ 没有发现同一 part_number 有不同 unit 的情况")
            else:
                print(f"✓ 发现 {len(multi_units)} 个 part_number 有多个 unit：")
                for row in multi_units[:10]:  # 只显示前10个
                    print(f"  part_number: {row[0]}, unit数量: {row[1]}, units: {row[2]}")
                if len(multi_units) > 10:
                    print(f"  ... 还有 {len(multi_units) - 10} 个")
            
            print("\n" + "=" * 60)
            print("总结：")
            print("=" * 60)
            if constraints:
                constraint_def = constraints[0][2]
                if 'part_number' in constraint_def and 'unit' in constraint_def:
                    print("✓ 数据库已使用组合唯一约束 (part_number, unit)")
                elif 'part_number' in constraint_def and 'unit' not in constraint_def:
                    print("❌ 数据库仍使用旧的唯一约束 (仅 part_number)")
                    print("   需要执行迁移脚本：docs/migrate_to_composite_unique_constraint.sql")
            else:
                print("❌ 没有找到唯一约束，需要执行迁移脚本")
            
    except Exception as e:
        print(f"❌ 检查失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    check_constraints()
