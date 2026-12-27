---@param arr table
---@return table the same list, shuffled in place
local function shuffle(arr)
    ---@type number
    local n = #arr

    while n > 1 do
        local k = math.random(n)
        arr[n], arr[k] = arr[k], arr[n]
        n = n - 1
    end

    return arr
end

return {
    shuffle = shuffle,
}
