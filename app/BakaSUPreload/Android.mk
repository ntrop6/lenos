LOCAL_PATH := $(call my-dir)

ifeq ($(LENOS_ROOT),bakasu)
include $(CLEAR_VARS)
LOCAL_MODULE := LenosBakaSUPreload
LOCAL_MODULE_CLASS := ETC
LOCAL_MODULE_PATH := $(TARGET_OUT_ETC)/lenos
LOCAL_MODULE_STEM := BakaSU.apk
LOCAL_SRC_FILES := BakaSU.apk
LOCAL_INIT_RC := lenos-bakasu.rc
LOCAL_REQUIRED_MODULES := LenosBakaSUInstall
include $(BUILD_PREBUILT)

include $(CLEAR_VARS)
LOCAL_MODULE := LenosBakaSUInstall
LOCAL_MODULE_CLASS := ETC
LOCAL_MODULE_PATH := $(TARGET_OUT_ETC)/lenos
LOCAL_MODULE_STEM := install-bakasu.sh
LOCAL_SRC_FILES := install-bakasu.sh
include $(BUILD_PREBUILT)
endif
