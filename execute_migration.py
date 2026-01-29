#!/usr/bin/env python3
"""
执行数据库迁移：将 part_number 唯一约束改为 (part_number, unit) 组合唯一约束
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils.db_manager import get_db_manager
from sqlalchemy import text

def execute_migration():
    """执行迁移"""
    db_manager = get_db_manager()
    
    # 初始化数据库连接
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config', 'settings.json')
    db_manager.initialize(config_path)
    
    try:
        with db_manager.get_session_context() as session:
            print("=" * 60)
            print("开始执行数据库迁移")
            print("=" * 60)
            
            # 步骤1：检查数据冲突
            print("\n步骤1：检查数据冲突...")
            result = session.execute(text("""
                SELECT 
                    part_number, 
                    unit, 
                    COUNT(*) as count
                FROM parts 
                GROUP BY part_number, unit 
                HAVING COUNT(*) > 1;
            """))
            conflicts = list(result)
            if conflicts:
                print(f"⚠️ 发现 {len(conflicts)} 个重复的 (part_number, unit) 组合，需要先处理")
                for row in conflicts:
                    print(f"  part_number: {row[0]}, unit: {row[1]}, 数量: {row[2]}")
                print("\n请先处理这些冲突数据，然后重新运行迁移脚本")
                return False
            else:
                print("✓ 没有发现数据冲突")
            
            # 步骤2：删除旧约束和索引
            print("\n步骤2：删除旧约束和索引...")
            try:
                session.execute(text("ALTER TABLE parts DROP CONSTRAINT IF EXISTS uk_part_number;"))
                print("✓ 已删除旧约束 uk_part_number")
            except Exception as e:
                print(f"  注意：删除旧约束时出错（可能不存在）: {e}")
            
            try:
                session.execute(text("DROP INDEX IF EXISTS idx_part_number;"))
                print("✓ 已删除旧索引 idx_part_number")
            except Exception as e:
                print(f"  注意：删除旧索引时出错（可能不存在）: {e}")
            
            try:
                session.execute(text("DROP INDEX IF EXISTS ix_parts_part_number;"))
                print("✓ 已删除旧索引 ix_parts_part_number")
            except Exception as e:
                print(f"  注意：删除旧索引时出错（可能不存在）: {e}")
            
            # 步骤3：添加新的组合唯一约束
            print("\n步骤3：添加新的组合唯一约束...")
            try:
                session.execute(text("""
                    ALTER TABLE parts 
                    ADD CONSTRAINT uk_part_number_unit UNIQUE (part_number, unit);
                """))
                print("✓ 已添加组合唯一约束 uk_part_number_unit")
            except Exception as e:
                print(f"❌ 添加约束失败: {e}")
                session.rollback()
                return False
            
            # 步骤4：创建新的索引
            print("\n步骤4：创建新的索引...")
            try:
                session.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_part_number_unit 
                    ON parts(part_number, unit);
                """))
                print("✓ 已创建复合索引 idx_part_number_unit")
            except Exception as e:
                print(f"  注意：创建索引时出错: {e}")
            
            try:
                session.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_part_number_only 
                    ON parts(part_number);
                """))
                print("✓ 已创建单独索引 idx_part_number_only")
            except Exception as e:
                print(f"  注意：创建索引时出错: {e}")
            
            # 提交更改
            session.commit()
            print("\n✓ 迁移完成！")
            
            # 步骤5：验证
            print("\n步骤5：验证迁移结果...")
            result = session.execute(text("""
                SELECT 
                    conname as constraint_name,
                    contype as constraint_type,
                    pg_get_constraintdef(oid) as constraint_definition
                FROM pg_constraint
                WHERE conrelid = 'parts'::regclass
                AND contype = 'u';
            """))
            constraints = list(result)
            if constraints:
                print("✓ 唯一约束：")
                for row in constraints:
                    print(f"  {row[0]}: {row[2]}")
            else:
                print("⚠️ 没有找到唯一约束（可能通过索引实现）")
            
            result = session.execute(text("""
                SELECT 
                    indexname,
                    indexdef
                FROM pg_indexes
                WHERE tablename = 'parts'
                AND indexname LIKE '%part_number%'
                ORDER BY indexname;
            """))
            indexes = list(result)
            if indexes:
                print("\n✓ 索引：")
                for row in indexes:
                    print(f"  {row[0]}")
            
            print("\n" + "=" * 60)
            print("迁移成功完成！")
            print("=" * 60)
            print("\n请重启应用程序以使用新的约束结构。")
            return True
            
    except Exception as e:
        print(f"\n❌ 迁移失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = execute_migration()
    sys.exit(0 if success else 1)
