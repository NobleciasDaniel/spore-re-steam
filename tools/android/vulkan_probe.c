/* Original standalone driver probe. No game inputs, surfaces, shaders or rendering.
 * Build with the Android NDK for arm64-v8a, API 26, linking only Vulkan and libc.
 * Exit 0 requires successful instance and graphics logical-device creation.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <vulkan/vulkan.h>

static void print_device_name(uint32_t index, const char *name) {
    printf("device.%u.name=", index);
    for (size_t i = 0; i < VK_MAX_PHYSICAL_DEVICE_NAME_SIZE && name[i]; ++i) {
        unsigned char c = (unsigned char)name[i];
        putchar(c >= 32 && c <= 126 ? c : '?');
    }
    putchar('\n');
}

int main(void) {
    printf("probe.schema=1\nprobe.uid=%u\ninstance.requested_api=1.0.0\n",
           (unsigned)getuid());
    VkApplicationInfo app = {
        .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName = "Original Vulkan capability probe",
        .apiVersion = VK_API_VERSION_1_0
    };
    VkInstanceCreateInfo info = {
        .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
        .pApplicationInfo = &app
    };
    VkInstance instance = VK_NULL_HANDLE;
    VkResult result = vkCreateInstance(&info, NULL, &instance);
    printf("instance.create_result=%d\n", result);
    if (result != VK_SUCCESS) return 1;

    int exit_code = 2;
    uint32_t count = 0;
    VkPhysicalDevice *devices = NULL;
    result = vkEnumeratePhysicalDevices(instance, &count, NULL);
    printf("devices.count_result=%d\ndevices.count=%u\n", result, count);
    if (result != VK_SUCCESS || count == 0 || count > 256) goto done;
    devices = calloc(count, sizeof(*devices));
    if (!devices) goto done;
    result = vkEnumeratePhysicalDevices(instance, &count, devices);
    printf("devices.enumerate_result=%d\ndevices.returned_count=%u\n", result, count);
    if (result != VK_SUCCESS) goto done;

    uint32_t created = 0;
    for (uint32_t i = 0; i < count; ++i) {
        VkPhysicalDeviceProperties props;
        VkPhysicalDeviceFeatures features;
        vkGetPhysicalDeviceProperties(devices[i], &props);
        vkGetPhysicalDeviceFeatures(devices[i], &features);
        print_device_name(i, props.deviceName);
        printf("device.%u.api_version=%u.%u.%u\n", i,
               VK_VERSION_MAJOR(props.apiVersion), VK_VERSION_MINOR(props.apiVersion),
               VK_VERSION_PATCH(props.apiVersion));
        printf("device.%u.vendor_id=%u\ndevice.%u.device_id=%u\n", i, props.vendorID, i, props.deviceID);
        printf("device.%u.driver_version_raw=%u\ndevice.%u.max_image_dimension_2d=%u\n",
               i, props.driverVersion, i, props.limits.maxImageDimension2D);
        printf("device.%u.geometry_shader_supported=%u\ndevice.%u.tessellation_shader_supported=%u\n",
               i, features.geometryShader, i, features.tessellationShader);
        printf("device.%u.sampler_anisotropy_supported=%u\ndevice.%u.texture_compression_bc_supported=%u\n",
               i, features.samplerAnisotropy, i, features.textureCompressionBC);

        uint32_t queue_count = 0;
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i], &queue_count, NULL);
        printf("device.%u.queue_family_count=%u\n", i, queue_count);
        if (queue_count == 0 || queue_count > 1024) continue;
        VkQueueFamilyProperties *queues = calloc(queue_count, sizeof(*queues));
        if (!queues) continue;
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i], &queue_count, queues);
        uint32_t graphics = UINT32_MAX;
        for (uint32_t q = 0; q < queue_count; ++q) {
            printf("device.%u.queue.%u.flags=%u\ndevice.%u.queue.%u.count=%u\n",
                   i, q, queues[q].queueFlags, i, q, queues[q].queueCount);
            if (graphics == UINT32_MAX && queues[q].queueCount > 0 &&
                    (queues[q].queueFlags & VK_QUEUE_GRAPHICS_BIT)) graphics = q;
        }
        free(queues);
        if (graphics == UINT32_MAX) continue;

        const float priority = 1.0f;
        VkDeviceQueueCreateInfo queue_info = {
            .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
            .queueFamilyIndex = graphics, .queueCount = 1, .pQueuePriorities = &priority
        };
        VkDeviceCreateInfo device_info = {
            .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
            .queueCreateInfoCount = 1, .pQueueCreateInfos = &queue_info
        };
        VkDevice device = VK_NULL_HANDLE;
        result = vkCreateDevice(devices[i], &device_info, NULL, &device);
        printf("device.%u.graphics_queue_family=%u\ndevice.%u.create_result=%d\n", i, graphics, i, result);
        if (result == VK_SUCCESS) {
            VkQueue queue = VK_NULL_HANDLE;
            vkGetDeviceQueue(device, graphics, 0, &queue);
            printf("device.%u.graphics_queue_available=%u\n", i, queue != VK_NULL_HANDLE);
            if (queue != VK_NULL_HANDLE) ++created;
            vkDestroyDevice(device, NULL);
        }
    }
    printf("devices.graphics_logical_devices_created=%u\n", created);
    exit_code = created ? 0 : 3;
done:
    free(devices);
    vkDestroyInstance(instance, NULL);
    printf("probe.exit_code=%d\n", exit_code);
    return exit_code;
}
