-- 标准词根。一行对应 Excel 的一行，中文名保留原始单元格。
CREATE TABLE IF NOT EXISTS naming_root (
  id BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',
  name_cn VARCHAR(512) COLLATE utf8mb4_bin NOT NULL COMMENT '名词中文名原文，同义词可写在同一单元格',
  name_en VARCHAR(256) NOT NULL COMMENT '名词英文全称',
  root_en VARCHAR(128) NOT NULL COMMENT '英文词根简称',
  PRIMARY KEY (id),
  UNIQUE KEY uk_naming_root_cn (name_cn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='标准词根';
