class Solution {
public:
    void setZeroes(vector<vector<int>>& matrix) {

        int row_numb = matrix.size();
        int col_numb = matrix[0].size();
        vector<pair<int,int>> zeroes;

        for (int r=0; r<row_numb; r++)
        {
            for (int c=0; c<col_numb; c++)
            {
                int el = matrix[r][c];
                if (el == 0)
                {
                    zeroes.push_back({r,c});
                }
            }
        }
        for (auto I:zeroes)
        {
            // Make row 0
            for (int i=0; i<col_numb; i++)
            {
                matrix[I.first][i] = 0;
            }
            // Make column 0
            for (int i=0; i<row_numb; i++)
            {
                matrix[i][I.second] = 0;
            }
        }
        
    }
};